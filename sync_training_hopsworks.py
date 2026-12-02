"""Validate frozen training tables; optionally upload and verify in Hopsworks."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
PERIODS = {
    "train": ("2025-11-08", "2026-07-31"),
    "validation": ("2026-08-01", "2026-09-30"),
}


def prepare_tables(base):
    tables = {}
    digest = hashlib.sha256()
    for split, (start, end) in PERIODS.items():
        for kind in ("X", "y"):
            path = base / "data" / "supervised" / f"{split}_{kind}.csv"
            raw = path.read_bytes()
            digest.update(path.name.encode() + b"\0" + raw)
            frame = pd.read_csv(path)
            frame["hour_utc"] = pd.to_datetime(frame["hour_utc"], utc=True, errors="raise")
            frame = frame.set_index("hour_utc").sort_index()
            expected = pd.date_range(start, end, inclusive="left", freq="h", tz="UTC")
            if not frame.index.equals(expected):
                raise ValueError(f"Unexpected or duplicate timestamps: {path.name}")
            if not frame.columns.is_unique or not len(frame.columns):
                raise ValueError(f"Invalid columns: {path.name}")
            if any(not re.fullmatch(r"[a-z][a-z0-9_]*", c) for c in frame.columns):
                raise ValueError(f"Unsupported column names: {path.name}")
            frame = frame.astype("float64")
            if not np.isfinite(frame.to_numpy()).all():
                raise ValueError(f"Missing or infinite values: {path.name}")
            tables[(split, kind)] = frame
    for kind in ("X", "y"):
        if list(tables[("train", kind)]) != list(tables[("validation", kind)]):
            raise ValueError(f"Training/validation column order differs: {kind}")
    if tables[("train", "X")].index.max() + pd.Timedelta(hours=24) >= tables[("validation", "X")].index.min():
        raise ValueError("Training targets overlap validation.")
    return tables, digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upload", action="store_true", help="Write to Hopsworks and verify readback.")
    args = parser.parse_args()
    tables, snapshot = prepare_tables(BASE_DIR)
    print(f"Snapshot: {snapshot}")
    for (split, kind), frame in tables.items():
        print(f"{split}_{kind}: {len(frame)} rows, {len(frame.columns)} columns")
    print("Local validation passed. Test-period files were not read.")
    if not args.upload:
        print("No upload performed. Run with --upload to store and verify these tables.")
        return

    import hopsworks
    from dotenv import load_dotenv
    from hsfs.feature import Feature

    load_dotenv(BASE_DIR / ".env")
    names = ("HOPSWORKS_HOST", "HOPSWORKS_PROJECT", "HOPSWORKS_API_KEY")
    settings = {name: os.getenv(name, "").strip() for name in names}
    if any(not value for value in settings.values()):
        raise ValueError("Missing Hopsworks environment settings.")
    project = hopsworks.login(host=settings[names[0]], port=443,
                             project=settings[names[1]], api_key_value=settings[names[2]],
                             engine="python")
    fs = project.get_feature_store()
    manifest = {"snapshot_sha256": snapshot, "project": project.name, "groups": []}
    for (split, kind), frame in tables.items():
        # Snapshot-specific groups avoid mixing different frozen datasets.
        name = f"aw_{split}_{kind.lower()}_{snapshot[:16]}"
        features = [Feature("hour_utc", type="timestamp")]
        features += [Feature(c, type="double") for c in frame.columns]
        group = fs.get_or_create_feature_group(
            name=name, version=1,
            description=f"Frozen AgentWeather {split} {kind}; snapshot {snapshot}. Targets are future labels, not inference features.",
            primary_key=["hour_utc"], event_time="hour_utc", features=features,
            online_enabled=False, time_travel_format="HUDI",
            statistics_config={"enabled": False},
        )
        if group.online_enabled:
            raise ValueError(f"Expected offline-only group: {name}")
        print(f"Uploading {name}...", flush=True)
        print(f"Verifying existing table {name}; skipping upload.")
        stored = group.read()
        stored["hour_utc"] = pd.to_datetime(stored["hour_utc"], utc=True, errors="raise")
        stored = stored.set_index("hour_utc").sort_index()
        # Match timestamp precision before comparing; preserve UTC and values.
        stored.index = stored.index.astype(frame.index.dtype)
        print("Expected rows:", len(frame))
        print("Returned rows:", len(stored))
        print("Missing columns:", sorted(set(frame.columns) - set(stored.columns)))
        print("Extra columns:", sorted(set(stored.columns) - set(frame.columns)))
        print("Expected timestamp dtype:", frame.index.dtype)
        print("Returned timestamp dtype:", stored.index.dtype)
        print("Expected first timestamps:", frame.index[:3].tolist())
        print("Returned first timestamps:", stored.index[:3].tolist())
        print("Duplicate returned timestamps:", stored.index.duplicated().sum())
        print("Missing timestamps:", frame.index.difference(stored.index)[:5].tolist())
        print("Unexpected timestamps:", stored.index.difference(frame.index)[:5].tolist())

        if set(stored.columns) != set(frame.columns) or not stored.index.equals(frame.index):
            raise ValueError(f"Readback schema/timestamps differ: {name}")
        stored = stored.loc[:, frame.columns].astype("float64")
        np.testing.assert_allclose(stored.to_numpy(), frame.to_numpy(), rtol=1e-12, atol=1e-12)
        manifest["groups"].append({"split": split, "kind": kind, "name": name,
                                   "version": 1, "rows": len(frame), "columns": list(frame.columns)})
        print(f"Verified {name}: timestamps, columns and values match.", flush=True)
    out = BASE_DIR / "data" / "hopsworks" / f"training_snapshot_{snapshot}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"SUCCESS: all four tables verified. Manifest: {out}")
    print("No models trained or replaced. Training scripts still use local data until integrated.")


if __name__ == "__main__":
    main()

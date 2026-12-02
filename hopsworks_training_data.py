"""Read verified Hopsworks training tables without uploading data."""

import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

PERIODS = {
    "train": ("2025-11-08", "2026-07-31"),
    "validation": ("2026-08-01", "2026-09-30"),
}


def validate_table(raw, entry):
    columns = entry["columns"]

    if (
        not raw.columns.is_unique
        or set(raw.columns) != {"hour_utc", *columns}
    ):
        raise ValueError(f"Unexpected columns in {entry['name']}")

    frame = raw.copy()
    frame["hour_utc"] = pd.to_datetime(
        frame["hour_utc"], utc=True, errors="raise"
    )
    frame = frame.set_index("hour_utc").sort_index()

    expected = pd.date_range(
        *PERIODS[entry["split"]],
        inclusive="left",
        freq="h",
        tz="UTC",
    )
    frame.index = frame.index.astype(expected.dtype)

    if len(frame) != entry["rows"] or not frame.index.equals(expected):
        raise ValueError(
            f"Missing, duplicate or unexpected timestamps: {entry['name']}"
        )

    frame = frame.loc[:, columns].astype("float64")

    if not np.isfinite(frame.to_numpy()).all():
        raise ValueError(f"Missing or infinite values: {entry['name']}")

    return frame


def load_snapshot(manifest_path, project_dir):
    raw_manifest = Path(manifest_path).read_bytes()
    manifest = json.loads(raw_manifest)
    snapshot = manifest["snapshot_sha256"]

    if not re.fullmatch(r"[0-9a-f]{64}", snapshot):
        raise ValueError("Invalid snapshot hash")

    entries = manifest["groups"]
    keys = [(entry["split"], entry["kind"]) for entry in entries]
    expected_keys = {
        (split, kind)
        for split in PERIODS
        for kind in ("X", "y")
    }

    if len(keys) != 4 or set(keys) != expected_keys:
        raise ValueError(
            "Manifest must contain exactly four training/validation tables"
        )

    for entry in entries:
        expected_name = (
            f"aw_{entry['split']}_{entry['kind'].lower()}_{snapshot[:16]}"
        )

        if (
            entry["name"] != expected_name
            or type(entry["version"]) is not int
            or entry["version"] != 1
        ):
            raise ValueError("Unexpected feature group name or version")

        columns = entry["columns"]
        if (
            not isinstance(columns, list)
            or not columns
            or len(set(columns)) != len(columns)
        ):
            raise ValueError("Invalid manifest columns")

    import hopsworks
    from dotenv import load_dotenv

    load_dotenv(Path(project_dir) / ".env")

    settings = {
        name: os.getenv(name, "").strip()
        for name in (
            "HOPSWORKS_HOST",
            "HOPSWORKS_PROJECT",
            "HOPSWORKS_API_KEY",
        )
    }

    if not all(settings.values()):
        raise ValueError("Missing Hopsworks settings")

    if settings["HOPSWORKS_PROJECT"] != manifest["project"]:
        raise ValueError("Configured project differs from manifest")

    project = hopsworks.login(
        host=settings["HOPSWORKS_HOST"],
        port=443,
        project=settings["HOPSWORKS_PROJECT"],
        api_key_value=settings["HOPSWORKS_API_KEY"],
        engine="python",
    )

    if project.name != manifest["project"]:
        raise ValueError("Connected project differs from manifest")

    feature_store = project.get_feature_store()
    tables = {}
    hashes = {}

    for entry in entries:
        print(
            f"Reading Hopsworks: {entry['name']} v{entry['version']}",
            flush=True,
        )
        group = feature_store.get_feature_group(
            name=entry["name"],
            version=entry["version"],
        )
        frame = validate_table(group.read(), entry)
        key = (entry["split"], entry["kind"])
        tables[key] = frame

        hashes[f"{key[0]}_{key[1]}"] = hashlib.sha256(
            frame.to_csv().encode()
        ).hexdigest()

    for kind in ("X", "y"):
        if list(tables[("train", kind)]) != list(
            tables[("validation", kind)]
        ):
            raise ValueError("Training/validation column order differs")

    provenance = {
        "source": "hopsworks",
        "project": project.name,
        "snapshot_sha256": snapshot,
        "manifest_sha256": hashlib.sha256(raw_manifest).hexdigest(),
        "groups": entries,
        "loaded_table_sha256": hashes,
    }

    return tables, provenance
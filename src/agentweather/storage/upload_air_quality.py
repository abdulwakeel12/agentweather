import argparse
import hashlib
import json
from datetime import UTC, datetime
import os
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from prepare_data import prepare_source

from src.agentweather.data.paths import PROJECT_ROOT as BASE_DIR
load_dotenv(BASE_DIR / ".env")


def prepare_batch():
    # Prepare and validate locally before connecting.
    df = prepare_source("air_quality")

    if df.isna().any().any():
        print("This upload expects complete air-quality records.")
        print("Missing values detected. Nothing uploaded.")
        raise SystemExit(1)

    # Convert pandas nullable types to ordinary types for this complete batch.
    numeric_columns = [
        "requested_latitude",
        "requested_longitude",
        "grid_latitude",
        "grid_longitude",
        "us_aqi",
        "pm2_5_ug_m3",
        "pm10_ug_m3",
        "uv_index",
    ]

    for column in numeric_columns:
        df[column] = df[column].astype("float64")

    for column in ("source", "data_type"):
        df[column] = df[column].astype(str)

    # Stable identifiers allow the same records to be uploaded again
    # without creating separate observations.
    record_ids = []

    for _, row in df.iterrows():
        identity = (
            f"{row['source']}|"
            f"{row['grid_latitude']:.6f}|"
            f"{row['grid_longitude']:.6f}|"
            f"{row['valid_time_utc'].isoformat()}"
        )
        record_ids.append(
            hashlib.sha256(identity.encode("utf-8")).hexdigest()
        )

    if not np.isfinite(df[numeric_columns].to_numpy(float)).all():
        raise ValueError("Non-finite air-quality values.")
    if df[["us_aqi", "pm2_5_ug_m3", "pm10_ug_m3", "uv_index"]].lt(0).any().any():
        raise ValueError("Negative air-quality values.")
    df.insert(0, "record_id", record_ids)

    if df.empty or df["record_id"].duplicated().any():
        raise ValueError("Empty batch or duplicate record IDs.")
    return df


def plan_append(remote, local):
    """Retain the stored retrieval time; reject revised measurement values."""
    from verify_air_quality import verify_batch
    if remote.empty:
        raise ValueError("Existing version 2 is empty. Inspect its job before another insert.")
    if set(remote.columns) != set(local.columns):
        raise ValueError("Version-2 schema differs from the local batch.")
    if remote["record_id"].isna().any() or remote["record_id"].duplicated().any():
        raise ValueError("Invalid stored record IDs.")
    expected = local.copy()
    common = local["record_id"].isin(remote["record_id"])
    stored = remote.set_index("record_id")
    if common.any():
        saved_times = stored.loc[local.loc[common, "record_id"], "retrieved_at_utc"]
        if pd.api.types.is_numeric_dtype(saved_times):
            raise ValueError("Numeric retrieval timestamps need explicit unit verification.")
        expected.loc[common, "retrieved_at_utc"] = pd.to_datetime(
            saved_times, utc=True, errors="raise"
        ).tolist()
        # All values except a later retrieval of the same observation must match.
        verify_batch(remote, expected.loc[common])
    return local.loc[~common].copy(), expected


def append_new_records(group, local):
    """Single-writer append, read-back verification, and preservation of older rows."""
    from verify_air_quality import verify_batch
    if (group.online_enabled or set(group.primary_key) != {"record_id"}
            or group.event_time != "valid_time_utc"):
        raise ValueError("Unexpected version-2 feature-group configuration.")
    before = group.read()
    missing, expected = plan_append(before, local)
    print(f"New records: {len(missing)}; already stored: {len(local)-len(missing)}", flush=True)
    if not missing.empty:
        print("Appending new IDs only. No automatic write retry.", flush=True)
        group.insert(missing, operation="insert", wait=True)
        after = group.read()
    else:
        after = before
    verify_batch(after, expected)
    verify_batch(after, before)
    if set(after["record_id"]) != set(before["record_id"]) | set(local["record_id"]):
        raise ValueError("Unexpected remote IDs after append; check for concurrent writers.")
    return {
        "status": "verified", "feature_group": "karachi_air_quality_estimates",
        "version": 2, "local_rows": len(local), "new_rows": len(missing),
        "retained_local_rows": len(local)-len(missing),
        "remote_rows_before": len(before), "remote_rows_after": len(after),
        "retrieval_policy": "preserve_stored_retrieval_for_unchanged_observation",
        "source_batch_sha256": hashlib.sha256(local.to_csv(index=False).encode()).hexdigest(),
        "verified_at_utc": datetime.now(UTC).isoformat(),
    }


def save_receipt(receipt):
    folder = BASE_DIR / "data" / "ingestion_receipts"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "air_quality_v2.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    print("Receipt:", path)


def main():
    parser = argparse.ArgumentParser(description="Upload air-quality records to an explicit version.")
    parser.add_argument("--version", type=int, choices=(1, 2), default=1)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--append-new", action="store_true",
                        help="Append only missing IDs to existing version 2 and verify read-back.")
    args = parser.parse_args()
    if args.append_new and args.version != 2:
        parser.error("--append-new requires --version 2")
    df = prepare_batch()
    print(f"Target: karachi_air_quality_estimates version {args.version}")
    if args.check_only:
        print(f"PASS: prepared {len(df)} records. No Hopsworks connection or upload.")
        return

    required = (
        "HOPSWORKS_API_KEY",
        "HOPSWORKS_PROJECT",
        "HOPSWORKS_HOST",
    )
    settings = {
        name: os.getenv(name, "").strip()
        for name in required
    }

    missing = [name for name, value in settings.items() if not value]
    if missing:
        print("Missing .env settings:", ", ".join(missing))
        raise SystemExit(1)

    print(f"Prepared {len(df)} air-quality records.")
    print("Connecting to Hopsworks...")

    import hopsworks

    project = hopsworks.login(
        host=settings["HOPSWORKS_HOST"],
        port=443,
        project=settings["HOPSWORKS_PROJECT"],
        api_key_value=settings["HOPSWORKS_API_KEY"],
        engine="python",
    )

    fs = project.get_feature_store()

    from verify_air_quality import verify_batch

    # Version 2 is an isolated recovery test, not an automatic migration.
    if args.version == 2:
        available = {(g.name, int(g.version)) for g in fs.get_feature_groups()}
        if ("karachi_air_quality_estimates", 2) in available:
            fg = fs.get_feature_group(name="karachi_air_quality_estimates", version=2)
            if args.append_new:
                receipt = append_new_records(fg, df)
                save_receipt(receipt)
                print("SUCCESS: version 2 append and read-back verified; older records preserved.")
                return
            print("Version 2 already exists. Verifying only; no repeated insert.")
            verify_batch(fg.read(), df)
            print("SUCCESS: existing version-2 batch matches. No upload performed.")
            return

    if args.append_new:
        raise ValueError("Version 2 must already exist and pass the initial upload test.")

    fg = fs.get_or_create_feature_group(
        name="karachi_air_quality_estimates",
        version=args.version,
        description=(
            "Karachi air-quality and UV estimates from Open-Meteo "
            "CAMS Global. Modelled estimates, not station measurements. "
            "AQI uses the US scale."
        ),
        primary_key=["record_id"],
        event_time="valid_time_utc",
        online_enabled=False,
        time_travel_format="HUDI",
        statistics_config={"enabled": False},
    )

    # Avoid silently using an existing group with different settings.
    if fg.online_enabled:
        print("This feature group has online storage enabled. Stopping.")
        raise SystemExit(1)

    print("Uploading records and waiting for ingestion...")
    fg.insert(df, wait=True)

    print("\nThe upload call completed.")
    print("Feature Group: karachi_air_quality_estimates")
    print("Version:", args.version)
    print(f"Records submitted: {len(df)}")
    print("Reading back stored records...")
    verify_batch(fg.read(), df)
    print(f"SUCCESS: version {args.version} upload and read-back verified.")
    if args.version == 2:
        print("Version 1 was not changed. Hourly collection still defaults to version 1.")


if __name__ == "__main__":
    main()

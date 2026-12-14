"""Read-only comparison of a prepared local batch with a chosen feature-group version."""
import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


def verify_batch(remote, local):
    """Compare every local field; permit unrelated older remote observations."""
    if local.empty or local["record_id"].duplicated().any():
        raise ValueError("Local batch is empty or has duplicate IDs.")
    if not remote.columns.is_unique or not set(local.columns).issubset(remote.columns):
        raise ValueError("Remote columns are missing or duplicated.")
    if remote["record_id"].isna().any() or remote["record_id"].duplicated().any():
        raise ValueError("Remote record IDs are missing or duplicated.")
    missing = set(local["record_id"]) - set(remote["record_id"])
    if missing:
        raise ValueError(f"{len(missing)} local records are absent remotely. Inspect the materialization job; do not blindly reinsert.")
    wanted = local.set_index("record_id").sort_index()
    stored = remote.set_index("record_id").loc[wanted.index, wanted.columns].copy()
    for column in wanted:
        if column in ("valid_time_utc", "retrieved_at_utc"):
            if pd.api.types.is_numeric_dtype(stored[column]):
                raise ValueError(f"{column} returned as numeric; its timestamp unit must be verified.")
            a = pd.to_datetime(stored[column], utc=True, errors="raise")
            b = pd.to_datetime(wanted[column], utc=True, errors="raise")
            if a.isna().any() or b.isna().any() or a.tolist() != b.tolist():
                raise ValueError(f"Timestamp mismatch: {column}")
        elif pd.api.types.is_numeric_dtype(wanted[column]):
            a = pd.to_numeric(stored[column], errors="raise").to_numpy(dtype=float)
            b = wanted[column].to_numpy(dtype=float)
            if not np.isfinite(a).all() or not np.isfinite(b).all() or not np.allclose(a,b,rtol=1e-12,atol=1e-12):
                raise ValueError(f"Numeric values differ: {column}")
        elif stored[column].isna().any() or stored[column].astype(str).tolist() != wanted[column].astype(str).tolist():
            raise ValueError(f"Stored values differ: {column}")
    print(f"PASS: {len(local)} local records match all {len(local.columns)} columns, including both timestamps.")
    print(f"Other remote records retained: {len(remote)-len(local)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=(1,2), default=1)
    args = parser.parse_args()
    from src.agentweather.storage.upload_air_quality import prepare_batch
    local = prepare_batch()
    load_dotenv(BASE_DIR / ".env")
    settings = {name: os.getenv(name, "").strip() for name in
                ("HOPSWORKS_API_KEY", "HOPSWORKS_PROJECT", "HOPSWORKS_HOST")}
    if not all(settings.values()):
        raise ValueError("Missing Hopsworks settings.")
    import hopsworks

    project = hopsworks.login(host=settings["HOPSWORKS_HOST"], port=443,
        project=settings["HOPSWORKS_PROJECT"], api_key_value=settings["HOPSWORKS_API_KEY"], engine="python")
    fg = project.get_feature_store().get_feature_group(
        name="karachi_air_quality_estimates", version=args.version)
    print(f"Reading version {args.version}; no upload or changes.")
    verify_batch(fg.read(), local)
    print("SUCCESS: read-only verification passed.")


if __name__ == "__main__":
    main()

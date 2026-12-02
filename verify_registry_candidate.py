"""Verify a registered Ridge candidate against its local original."""

import hashlib
import json
import os
from pathlib import Path

import hopsworks
import joblib
import numpy as np
import pandas as pd
import sklearn
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
RUN_DIR = (
    BASE_DIR
    / "data"
    / "models"
    / "ridge_tuned_20261202T192244340920"
)

MODEL_NAME = "agentweather_ridge_candidate"
MODEL_VERSION = 1

FILES = [
    "candidate.joblib",
    "selection_summary.csv",
    "selected_comparison.csv",
]


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    receipt = json.loads(
        (RUN_DIR / "registry_receipt.json").read_text(encoding="utf-8")
    )

    if (
        receipt["model_name"] != MODEL_NAME
        or receipt["model_version"] != MODEL_VERSION
    ):
        raise ValueError("Receipt does not match the requested model version.")

    original_hash = file_hash(RUN_DIR / "candidate.joblib")
    if original_hash != receipt["candidate_sha256"]:
        raise ValueError("Local candidate has changed since registration.")

    load_dotenv(BASE_DIR / ".env")

    settings = {
        name: os.getenv(name, "").strip()
        for name in (
            "HOPSWORKS_HOST",
            "HOPSWORKS_PROJECT",
            "HOPSWORKS_API_KEY",
        )
    }

    if not all(settings.values()):
        raise ValueError("Missing Hopsworks settings.")

    if settings["HOPSWORKS_PROJECT"] != receipt["project"]:
        raise ValueError("Configured project differs from registration.")

    project = hopsworks.login(
        host=settings["HOPSWORKS_HOST"],
        port=443,
        project=settings["HOPSWORKS_PROJECT"],
        api_key_value=settings["HOPSWORKS_API_KEY"],
        engine="python",
    )

    if project.name != receipt["project"]:
        raise ValueError("Connected to an unexpected project.")

    registry = project.get_model_registry()
    model = registry.get_model(MODEL_NAME, version=MODEL_VERSION)

    if model is None:
        raise ValueError("Registered model was not found.")

    print(f"Downloading {MODEL_NAME}, version {MODEL_VERSION}...")
    downloaded = Path(model.download())

    # Accommodate a downloaded directory containing a nested model folder.
    candidates = list(downloaded.rglob("candidate.joblib"))

    if len(candidates) != 1:
        raise ValueError(
            f"Expected one downloaded candidate; found {len(candidates)}."
        )

    model_dir = candidates[0].parent

    for name in FILES:
        remote_file = model_dir / name
        if not remote_file.is_file():
            raise FileNotFoundError(f"Missing downloaded file: {name}")

        if file_hash(remote_file) != file_hash(RUN_DIR / name):
            raise ValueError(f"Downloaded file differs: {name}")

        print(f"PASS: identical file — {name}")

    metadata = json.loads(
        (model_dir / "candidate_metadata.json").read_text(
            encoding="utf-8"
        )
    )

    if metadata["status"] != "candidate_not_promoted":
        raise ValueError("Unexpected candidate status.")

    if metadata["source_run"] != RUN_DIR.name:
        raise ValueError("Downloaded metadata refers to another run.")

    provenance = metadata["training_data_provenance"]
    if (
        provenance["source"] != "hopsworks"
        or provenance["project"] != receipt["project"]
        or provenance["snapshot_sha256"]
        != receipt["training_snapshot_sha256"]
    ):
        raise ValueError("Training provenance differs from registration.")

    for name in FILES:
        if metadata["file_sha256"][name] != file_hash(model_dir / name):
            raise ValueError(f"Metadata checksum differs: {name}")

    if metadata["sklearn_version"] != sklearn.__version__:
        raise ValueError("Use the scikit-learn version used for training.")

    # Deserialize only after matching the downloaded model to the local hash.
    local = joblib.load(RUN_DIR / "candidate.joblib")
    remote = joblib.load(model_dir / "candidate.joblib")

    if local["feature_columns"] != remote["feature_columns"]:
        raise ValueError("Feature order differs.")

    if local["target_columns"] != remote["target_columns"]:
        raise ValueError("Target order differs.")

    if (
        local["selected_alpha_by_metric"]
        != remote["selected_alpha_by_metric"]
    ):
        raise ValueError("Selected Ridge settings differ.")

    # Use the same 24 saved validation inputs for both copies.
    # This is a reproduction check, not a new accuracy evaluation.
    sample = pd.read_csv(
        BASE_DIR / "data" / "supervised" / "validation_X.csv",
        nrows=24,
    )

    columns = local["feature_columns"]

    if len(sample) != 24:
        raise ValueError("Expected 24 validation input rows.")

    if set(sample.columns) != {"hour_utc", *columns}:
        raise ValueError("Validation feature columns differ.")

    sample = sample.loc[:, columns].astype("float64")

    if not np.isfinite(sample.to_numpy()).all():
        raise ValueError("Invalid validation input values.")

    local_pipelines = local["pipelines_by_alpha"]
    remote_pipelines = remote["pipelines_by_alpha"]

    if set(local_pipelines) != set(remote_pipelines):
        raise ValueError("Downloaded Ridge pipelines differ.")

    max_difference = 0.0

    for alpha in sorted(local_pipelines):
        expected = local_pipelines[alpha].predict(sample)
        actual = remote_pipelines[alpha].predict(sample)

        if (
            expected.shape != actual.shape
            or not np.isfinite(expected).all()
            or not np.isfinite(actual).all()
        ):
            raise ValueError(f"Invalid predictions for alpha={alpha}.")

        np.testing.assert_allclose(
            actual,
            expected,
            rtol=1e-10,
            atol=1e-10,
        )

        difference = float(np.max(np.abs(actual - expected)))
        max_difference = max(max_difference, difference)
        print(f"PASS: predictions match for alpha={alpha}")

    report = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "candidate_sha256": original_hash,
        "downloaded_directory": str(model_dir),
        "validation_sample_rows": len(sample),
        "maximum_prediction_difference": max_difference,
        "status": "retrieval_and_reproduction_verified",
        "promoted": False,
    }

    report_path = RUN_DIR / "registry_verification.json"
    report_path.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSUCCESS: registry files and predictions verified.")
    print(f"Verification report: {report_path}")
    print("No models trained, uploaded or promoted.")


if __name__ == "__main__":
    main()
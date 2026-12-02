"""Register a locally trained Ridge candidate without promoting it."""

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

METRICS = [
    "us_aqi",
    "temperature_c",
    "precipitation_mm",
    "humidity_pct",
    "uv_index",
    "wind_speed_ms",
]

MODEL_NAME = "agentweather_ridge_candidate"

FILES = [
    "candidate.joblib",
    "selection_summary.csv",
    "selected_comparison.csv",
]


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_candidate(run_dir):
    for name in FILES:
        if not (run_dir / name).is_file():
            raise FileNotFoundError(f"Missing file: {run_dir / name}")

    summary = pd.read_csv(run_dir / "selection_summary.csv")
    comparison = pd.read_csv(run_dir / "selected_comparison.csv")

    if (
        len(summary) != len(METRICS)
        or summary["metric"].duplicated().any()
        or set(summary["metric"]) != set(METRICS)
    ):
        raise ValueError("Expected exactly six unique summary metrics.")

    expected_keys = {
        (metric, horizon)
        for metric in METRICS
        for horizon in range(1, 25)
    }
    actual_keys = set(
        zip(
            comparison["metric"],
            comparison["horizon_hours"],
            strict=True,
        )
    )

    if len(comparison) != 144 or actual_keys != expected_keys:
        raise ValueError("Expected 144 unique metric/horizon results.")

    if not comparison["variant"].eq("bounded").all():
        raise ValueError("Expected bounded Ridge evaluation results.")

    score_columns = [
        "mae_ridge",
        "rmse_ridge",
        "mae_baseline",
        "rmse_baseline",
    ]
    scores = comparison[score_columns].to_numpy(dtype=float)

    if not np.isfinite(scores).all() or (scores < 0).any():
        raise ValueError("Invalid evaluation scores.")

    summary = summary.set_index("metric")

    # Load only the candidate generated locally by your training script.
    artifact = joblib.load(run_dir / "candidate.joblib")
    provenance = artifact["training_data_provenance"]

    if provenance.get("source") != "hopsworks":
        raise ValueError("Candidate was not marked as trained from Hopsworks.")

    if not provenance.get("groups") or not provenance.get("snapshot_sha256"):
        raise ValueError("Missing training-data provenance.")

    if artifact["sklearn_version"] != sklearn.__version__:
        raise ValueError(
            "Installed scikit-learn differs from the training version."
        )

    expected_targets = [
        f"{metric}_t_plus_{horizon}h"
        for horizon in range(1, 25)
        for metric in METRICS
    ]
    if artifact["target_columns"] != expected_targets:
        raise ValueError("Unexpected target columns or order.")

    metrics = {}

    for metric in METRICS:
        rows = comparison.loc[comparison["metric"].eq(metric)]
        selected_alpha = float(summary.loc[metric, "selected_alpha"])

        if not rows["alpha"].eq(selected_alpha).all():
            raise ValueError(f"Score alpha mismatch: {metric}")

        if (
            float(artifact["selected_alpha_by_metric"][metric])
            != selected_alpha
        ):
            raise ValueError(f"Model alpha mismatch: {metric}")

        if selected_alpha not in artifact["pipelines_by_alpha"]:
            raise ValueError(f"Missing Ridge pipeline: {metric}")

        ridge_rmse = float(rows["rmse_ridge"].mean())
        baseline_rmse = float(rows["rmse_baseline"].mean())

        if not np.isclose(
            ridge_rmse,
            float(summary.loc[metric, "ridge_mean_rmse"]),
            rtol=1e-9,
            atol=1e-12,
        ):
            raise ValueError(f"Ridge summary mismatch: {metric}")

        if not np.isclose(
            baseline_rmse,
            float(summary.loc[metric, "baseline_mean_rmse"]),
            rtol=1e-9,
            atol=1e-12,
        ):
            raise ValueError(f"Baseline summary mismatch: {metric}")

        expected_choice = (
            "ridge" if ridge_rmse < baseline_rmse else "baseline"
        )
        if summary.loc[metric, "provisional_choice"] != expected_choice:
            raise ValueError(f"Selection mismatch: {metric}")

        metrics[f"{metric}_validation_mean_rmse"] = ridge_rmse
        metrics[f"{metric}_baseline_mean_rmse"] = baseline_rmse

    metadata = {
        "status": "candidate_not_promoted",
        "source_run": run_dir.name,
        "model_family": "ridge",
        "selection_rule": artifact["selection_rule"],
        "training_data_provenance": provenance,
        "feature_columns": artifact["feature_columns"],
        "target_columns": artifact["target_columns"],
        "sklearn_version": artifact["sklearn_version"],
        "training_start": artifact["training_start"],
        "training_end": artifact["training_end"],
        "validation_start": artifact["validation_start"],
        "validation_end": artifact["validation_end"],
        "metrics": metrics,
        "file_sha256": {
            name: file_hash(run_dir / name)
            for name in FILES
        },
        "limitations": [
            "Validation results, not a new independent test evaluation.",
            "Baseline scores came from the existing local baseline file.",
            "Registration does not approve deployment or replace models.",
            "This bundle contains six continuous-metric Ridge candidates.",
        ],
    }

    return metrics, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--upload", action="store_true")
    args = parser.parse_args()

    run_dir = args.run.resolve()
    metrics, metadata = validate_candidate(run_dir)

    print(f"Candidate validated: {run_dir.name}")
    print("All six summary rows agree with the 144 horizon results.")
    print("Training source: Hopsworks")
    print("Status: candidate, not promoted")

    if not args.upload:
        print("Check complete. No registry upload performed.")
        return

    receipt_path = run_dir / "registry_receipt.json"
    if receipt_path.exists():
        raise FileExistsError(
            f"A registration receipt already exists: {receipt_path}. "
            "Check it before creating another registry version."
        )

    import hopsworks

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
        raise ValueError("Missing Hopsworks environment settings.")

    expected_project = metadata["training_data_provenance"]["project"]
    if settings["HOPSWORKS_PROJECT"] != expected_project:
        raise ValueError("Registry project differs from training project.")

    # Stage only the model, its scores and provenance.
    with tempfile.TemporaryDirectory(prefix="agentweather_registry_") as tmp:
        package_dir = Path(tmp)

        for name in FILES:
            shutil.copy2(run_dir / name, package_dir / name)
            if file_hash(package_dir / name) != metadata["file_sha256"][name]:
                raise ValueError(f"File changed during staging: {name}")

        (package_dir / "candidate_metadata.json").write_text(
            json.dumps(metadata, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )

        project = hopsworks.login(
            host=settings["HOPSWORKS_HOST"],
            port=443,
            project=settings["HOPSWORKS_PROJECT"],
            api_key_value=settings["HOPSWORKS_API_KEY"],
            engine="python",
        )

        if project.name != expected_project:
            raise ValueError("Connected to an unexpected project.")

        registry = project.get_model_registry()
        model = registry.python.create_model(
            name=MODEL_NAME,
            metrics=metrics,
            description=(
                "AgentWeather Ridge candidate trained from verified "
                "Hopsworks training tables. Validation scores only. "
                "Not promoted to production."
            ),
        )

        print("Uploading candidate to the Model Registry...", flush=True)
        model.save(str(package_dir))

        receipt = {
            "project": project.name,
            "model_name": MODEL_NAME,
            "model_version": int(model.version),
            "source_run": run_dir.name,
            "status": "candidate_not_promoted",
            "candidate_sha256": metadata["file_sha256"]["candidate.joblib"],
            "training_snapshot_sha256": metadata[
                "training_data_provenance"
            ]["snapshot_sha256"],
        }

        receipt_path.write_text(
            json.dumps(receipt, indent=2) + "\n",
            encoding="utf-8",
        )

        print(
            f"SUCCESS: registered {MODEL_NAME}, version {model.version}."
        )
        print(f"Receipt: {receipt_path}")
        print("Deployed models and evaluation_plan.json were not changed.")


if __name__ == "__main__":
    main()
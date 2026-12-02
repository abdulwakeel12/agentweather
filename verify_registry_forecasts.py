"""Compare original and registry-bundle forecasts without retraining."""

import gc
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import AgentWeatherForecaster
from train_statistical import load_frame
from verify_saved_models import compare, read_validation

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"

BUNDLE_ID = (
    "57cd718d97001c64ff796e051385176a771858302f0df24d1398df1659183aaf"
)
BUNDLE = (
    DATA
    / "registry_cache"
    / "selected_bundle_v1_57cd718d97001c64"
)

# Tolerances follow the existing saved-model verification script.
TOLERANCES = {
    "us_aqi": (1e-8, 1e-8),
    "temperature_c": (1e-7, 1e-7),
    "precipitation_mm": (1e-5, 1e-5),
    "humidity_pct": (1e-5, 1e-5),
    "uv_index": (1e-8, 1e-8),
    "wind_speed_ms": (1e-5, 1e-5),
    "rain_probability": (1e-10, 1e-8),
    "wind_direction_deg": (1e-5, 0),
}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def check_bundle():
    report = json.loads(
        (BUNDLE / "registry_verification.json").read_text(
            encoding="utf-8"
        )
    )

    if (
        report["bundle_id"] != BUNDLE_ID
        or report["model_version"] != 1
        or report["model_name"]
        != "agentweather_selected_forecast_bundle"
        or report["status"] != "files_verified_not_deployed"
        or report["files_verified"] != 14
    ):
        raise ValueError("Unexpected bundle verification report.")

    # Compare all extracted model/history files with the local originals.
    # The previously generated verification report is not an inference file.
    relative_files = sorted(
        path.relative_to(BUNDLE)
        for path in BUNDLE.rglob("*")
        if path.is_file()
        and path.relative_to(BUNDLE).as_posix()
        != "registry_verification.json"
    )

    if len(relative_files) != 14:
        raise ValueError("Expected exactly 14 bundle files.")

    hashes = {}

    for relative in relative_files:
        original = BASE / relative
        downloaded = BUNDLE / relative

        if not original.is_file():
            raise FileNotFoundError(f"Missing original: {original}")

        original_hash = digest(original)

        if digest(downloaded) != original_hash:
            raise ValueError(f"Original and bundle differ: {relative}")

        hashes[relative.as_posix()] = original_hash

    print("PASS: all 14 bundle files match the local originals.")
    return hashes


def generate_forecasts(project_dir, origins, features, history):
    import tensorflow as tf

    forecaster = AgentWeatherForecaster(project_dir=project_dir)
    outputs = []

    for origin in origins:
        print(
            f"Forecasting from {project_dir.name}: {origin}",
            flush=True,
        )

        output = forecaster.forecast(
            origin,
            features.loc[[origin]].copy(),
            history.loc[:origin].copy(),
        )

        if output["horizon_hours"].tolist() != list(range(1, 25)):
            raise ValueError("Expected 24 ordered forecast horizons.")

        outputs.append(output)

    del forecaster
    gc.collect()
    tf.keras.backend.clear_session()

    return pd.concat(outputs, ignore_index=True)


def main():
    import tensorflow as tf

    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(1)

    print("AgentWeather — Registry Forecast Comparison")
    file_hashes = check_bundle()

    feature_path = DATA / "supervised" / "validation_X.csv"
    validation_path = DATA / "splits" / "validation.csv"

    features = read_validation(feature_path)

    if features.empty or not np.isfinite(
        features.to_numpy(dtype=float)
    ).all():
        raise ValueError("Invalid validation features.")

    train = load_frame(
        DATA / "splits" / "train.csv",
        "2025-11-01",
        "2026-08-01",
    )
    validation = load_frame(
        validation_path,
        "2026-08-01",
        "2026-10-01",
    )

    history = pd.concat([train, validation]).sort_index()

    expected_hours = pd.date_range(
        history.index.min(),
        history.index.max(),
        freq="h",
        tz="UTC",
    )
    history.index = history.index.astype(expected_hours.dtype)

    if not history.index.equals(expected_hours):
        raise ValueError("History has missing or duplicate hours.")

    positions = [0, len(features) // 2, len(features) - 1]
    origins = features.index[positions]

    original = generate_forecasts(
        BASE, origins, features, history
    )
    registry = generate_forecasts(
        BUNDLE, origins, features, history
    )

    # Confirm that times, horizons, model labels and wind validity agree.
    metadata_columns = [
        column
        for column in original.columns
        if column not in TOLERANCES
    ]

    if list(original.columns) != list(registry.columns):
        raise ValueError("Forecast output columns differ.")

    pd.testing.assert_frame_equal(
        original[metadata_columns],
        registry[metadata_columns],
        check_exact=True,
    )

    index_columns = ["prediction_time_utc", "horizon_hours"]
    original = original.set_index(index_columns)
    registry = registry.set_index(index_columns)

    rows = []

    for metric, (atol, rtol) in TOLERANCES.items():
        row = compare(
            model="registry_bundle_v1_vs_original",
            metric=metric,
            predicted=registry[[metric]],
            saved=original[[metric]],
            atol=atol,
            rtol=rtol,
            angular=(metric == "wind_direction_deg"),
        )
        # compare() counts rows; here each row is one forecast horizon.
        row["prediction_times"] = len(origins)
        row["horizons_per_prediction"] = 24
        rows.append(row)

    results = pd.DataFrame(rows)
    passed = bool(results["passed"].all())

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    output_dir = DATA / "evaluation" / f"registry_bundle_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=False)

    results.to_csv(output_dir / "comparison.csv", index=False)

    metadata = {
        "bundle_id": BUNDLE_ID,
        "registry_version": 1,
        "forecast_origins": [origin.isoformat() for origin in origins],
        "metrics_checked": list(TOLERANCES),
        "horizons_per_origin": 24,
        "passed": passed,
        "bundle_file_sha256": file_hashes,
        "validation_features_sha256": digest(feature_path),
        "validation_history_sha256": digest(validation_path),
        "forecast_code_sha256": digest(BASE / "forecast.py"),
        "scope": "Three-origin reproduction check, not accuracy evaluation",
        "deployed": False,
    }

    (output_dir / "verification.json").write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nComparison summary:")
    print(
        results[
            [
                "metric",
                "values_checked",
                "max_absolute_difference",
                "passed",
            ]
        ].to_string(index=False)
    )
    print(f"\nReport saved to: {output_dir}")

    if not passed:
        raise SystemExit(
            "FAIL: forecasts differ. Share the report before proceeding."
        )

    print("\nPASS: all eight outputs match across three forecast origins.")
    print("No training, uploads, promotion or workflow changes performed.")


if __name__ == "__main__":
    main()
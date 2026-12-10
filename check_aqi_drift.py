"""Compare AQI errors in an evaluation ZIP with validation errors by horizon."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

METHODS = ("selected_models", "previous_day", "persistence")


def csv_rows(archive, name):
    text = archive.read(name).decode("utf-8-sig")
    return csv.DictReader(io.StringIO(text))


def load_validation(path):
    suffix = "random_forest_20261120T135049251958/validation_comparison.csv"
    with ZipFile(path) as archive:
        matches = [name for name in archive.namelist() if name.endswith(suffix)]
        if len(matches) != 1:
            raise ValueError("Expected one validation CSV for the selected random forest.")
        scores = {}
        for row in csv_rows(archive, matches[0]):
            if row["metric"] != "us_aqi":
                continue
            hour = int(row["horizon_hours"])
            value = float(row["rmse_rf"])
            if hour in scores or not math.isfinite(value) or value < 0:
                raise ValueError(f"Invalid validation RMSE at horizon {hour}.")
            scores[hour] = value
    if set(scores) != set(range(1, 25)):
        raise ValueError("Expected AQI validation scores for all 24 horizons.")
    return scores


def load_forecasts(path):
    pairs = defaultdict(dict)
    checks = []
    with ZipFile(path) as archive:
        # Review the first forecast issued from each input cutoff.
        first_by_cutoff = {}
        for member in archive.namelist():
            if not member.endswith("/comparison_by_target.csv"):
                continue
            directory = member.rsplit("/", 1)[0]
            metadata = json.loads(archive.read(directory + "/evaluation_metadata.json"))
            cutoff = datetime.fromisoformat(metadata["input_cutoff_utc"])
            issued = datetime.fromisoformat(metadata["forecast_generated_at_utc"])
            candidate = (issued, member)
            if cutoff not in first_by_cutoff or candidate < first_by_cutoff[cutoff]:
                first_by_cutoff[cutoff] = candidate

        for _, name in sorted(first_by_cutoff.values()):
            folder = name.rsplit("/", 1)[0]
            meta = json.loads(archive.read(folder + "/evaluation_metadata.json"))
            origin = datetime.fromisoformat(meta["input_cutoff_utc"])
            generated = datetime.fromisoformat(meta["forecast_generated_at_utc"])
            checked = datetime.fromisoformat(meta["checked_at_utc"])
            checks.append(checked)

            for row in csv_rows(archive, name):
                if row["metric"] != "us_aqi" or row["scored"].lower() != "true":
                    continue
                target = datetime.fromisoformat(row["valid_time_utc"])
                hour = (target - origin).total_seconds() / 3600
                if hour not in range(1, 25) or target > checked:
                    raise ValueError("Invalid scored target time.")
                if target - timedelta(hours=1) < generated:
                    raise ValueError("Scored target interval began before generation.")

                actual = float(row["reference"])
                prediction = float(row["prediction"])
                method = row["method"]
                group = pairs[origin, int(hour)]
                if method in group or not all(map(math.isfinite, (actual, prediction))):
                    raise ValueError("Duplicate forecast or nonfinite value.")
                group[method] = (actual, prediction)
    return pairs, checks


def analyze(batch, reference_zip):
    validation = load_validation(reference_zip)
    pairs, checks = load_forecasts(batch)
    errors = defaultdict(lambda: defaultdict(list))

    for (_, hour), group in pairs.items():
        if set(group) != set(METHODS):
            raise ValueError("A scored target is missing a comparison method.")
        if len({actual for actual, _ in group.values()}) != 1:
            raise ValueError("The three methods have different reference values.")
        for method, (actual, prediction) in group.items():
            errors[hour][method].append((prediction - actual) ** 2)

    scores = {
        hour: {method: math.sqrt(mean(values)) for method, values in methods.items()}
        for hour, methods in sorted(errors.items())
    }
    averages = {
        method: mean(row[method] for row in scores.values()) for method in METHODS
    } if scores else {}
    threshold = mean(validation[hour] for hour in scores) if scores else None
    action = "insufficient_data"
    if scores and min(len(errors[h]["selected_models"]) for h in scores) >= 2:
        action = (
            "flagged_for_review_locally"
            if averages["selected_models"] > threshold
            else "below_or_equal_to_reference"
        )

    return {
        "metric": "us_aqi",
        "drift_type": "model_error_review",
        "time_utc": max(checks).isoformat() if checks else None,
        "score": averages.get("selected_models"),
        "threshold": threshold,
        "action_taken": action,
        "rule": "Descriptive review only; minimum two distinct origins per included horizon.",
        "matched_pairs": len(pairs),
        "origins": len({origin for origin, _ in pairs}),
        "distinct_target_hours": len({
            origin + timedelta(hours=hour) for origin, hour in pairs
        }),
        "mean_horizon_rmse": averages,
        "horizon_rmse": scores,
        "reference": "CAMS Global estimate",
        "source_sha256": hashlib.sha256(batch.read_bytes()).hexdigest(),
        "retraining_triggered": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evaluation", type=Path)
    parser.add_argument("validation", type=Path)
    args = parser.parse_args()
    report = analyze(args.evaluation, args.validation)
    output = Path("data/monitoring") / f"aqi_drift_{report['source_sha256']}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["action_taken"], "score =", report["score"], "reference =", report["threshold"])
    print(output.resolve())

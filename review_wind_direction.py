"""Score wind direction using the same eligibility rules as Ridge validation."""
import csv
import hashlib
import io
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from zipfile import ZipFile


def number(value):
    return float(value) if value else math.nan


def score_run(rows, origin, issued, checked):
    needed = {
        ("wind_speed_ms", "previous_day"),
        ("wind_direction_deg", "selected_models"),
        ("wind_direction_deg", "previous_day"),
    }
    targets = defaultdict(dict)
    for row in rows:
        field = row["metric"], row["method"]
        if field not in needed:
            continue
        target = datetime.fromisoformat(row["valid_time_utc"])
        if field in targets[target]:
            raise ValueError(f"Duplicate wind row at {target}: {field}")
        targets[target][field] = row

    for target, fields in targets.items():
        hour = (target - origin).total_seconds() / 3600
        if hour not in range(1, 25) or target > checked or target - timedelta(hours=1) < issued:
            raise ValueError(f"Invalid scored interval at {target}")
        speed = fields["wind_speed_ms", "previous_day"]
        model = fields["wind_direction_deg", "selected_models"]
        previous = fields["wind_direction_deg", "previous_day"]

        # The stored model direction is missing when its predicted vector was invalid.
        actual = number(model["reference"])
        predicted = number(model["prediction"])
        baseline = number(previous["prediction"])
        speeds = [number(speed[k]) for k in ("reference", "prediction")]
        if not all(math.isfinite(s) and s > 0 for s in speeds):
            continue
        if all(math.isfinite(a) for a in (actual, predicted, baseline)):
            yield int(hour), abs((predicted - actual + 180) % 360 - 180)


def main(batch):
    refs = json.loads(Path("monitoring/references/wind_direction_mae.json").read_text())
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    path = Path("data/monitoring") / f"aqi_drift_{digest}.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    if report["source_sha256"] != digest:
        raise ValueError("Review belongs to a different evaluation ZIP.")

    first = {}
    errors = defaultdict(list)
    with ZipFile(batch) as archive:
        for name in archive.namelist():
            if not name.endswith("/comparison_by_target.csv"):
                continue
            folder = name.rsplit("/", 1)[0]
            meta = json.loads(archive.read(folder + "/evaluation_metadata.json"))
            origin, issued, checked = (
                datetime.fromisoformat(meta[k])
                for k in ("input_cutoff_utc", "forecast_generated_at_utc", "checked_at_utc")
            )
            candidate = issued, name, checked
            if origin not in first or candidate < first[origin]:
                first[origin] = candidate

        for origin, (issued, name, checked) in first.items():
            rows = csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig")))
            for hour, error in score_run(rows, origin, issued, checked):
                errors[hour].append(error)

    score = mean(mean(values) for values in errors.values()) if errors else None
    reference = mean(refs[str(h)] for h in errors) if errors else None
    status = "Insufficient data"
    if errors and min(map(len, errors.values())) >= 2:
        status = "Flagged for review" if score > reference else "Within reference"

    wind, = [r for r in report["metric_reviews"] if r["Output"] == "wind_direction_deg"]
    wind.update(Error=score, Reference=reference, Status=status)
    pairs = sum(map(len, errors.values()))
    report["wind_direction_scored_pairs"] = pairs
    path.write_text(json.dumps(report, allow_nan=False, indent=2) + "\n", encoding="utf-8")
    print("Wind angular MAE:", score, "reference:", reference, status, "pairs:", pairs)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

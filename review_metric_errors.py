"""Add per-output forecast error scores to the current AQI review."""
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

batch = Path(sys.argv[1])
digest = hashlib.sha256(batch.read_bytes()).hexdigest()
report_path = Path("data/monitoring") / f"aqi_drift_{digest}.json"
report = json.loads(report_path.read_text(encoding="utf-8"))
if report["source_sha256"] != digest:
    raise ValueError("AQI review and evaluation batch differ.")

refs = json.loads(Path("monitoring/references/metric_errors.json").read_text())
errors = defaultdict(list)
first = {}
with ZipFile(batch) as z:
    for name in z.namelist():
        if not name.endswith("/comparison_by_target.csv"):
            continue
        folder = name.rsplit("/", 1)[0]
        meta = json.loads(z.read(folder + "/evaluation_metadata.json"))
        origin, issued, checked = (
            datetime.fromisoformat(meta[k])
            for k in ("input_cutoff_utc", "forecast_generated_at_utc", "checked_at_utc")
        )
        candidate = (issued, name, checked)
        if origin not in first or candidate < first[origin]:
            first[origin] = candidate

    for origin, (issued, name, checked) in first.items():
        seen = set()
        for row in csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))):
            metric = row["metric"]
            if metric not in refs or row["method"] != "selected_models" or row["scored"].lower() != "true":
                continue
            target = datetime.fromisoformat(row["valid_time_utc"])
            hour = (target - origin).total_seconds() / 3600
            if hour not in range(1, 25) or target > checked or target - timedelta(hours=1) < issued:
                raise ValueError("Invalid scored target time.")
            key = metric, int(hour)
            actual, prediction = float(row["reference"]), float(row["prediction"])
            if key in seen or not all(map(math.isfinite, (actual, prediction))):
                raise ValueError(f"Invalid or duplicate scored row for {key}")
            if metric == "rain_probability" and (actual not in (0, 1) or not 0 <= prediction <= 1):
                raise ValueError("Invalid rain probability or event.")
            seen.add(key)
            errors[key].append((prediction - actual) ** 2)

results = []
for metric, validation in refs.items():
    groups = [(hour, v) for (m, hour), v in errors.items() if m == metric]
    measure = "Brier" if metric == "rain_probability" else "RMSE"
    score = mean(mean(v) if measure == "Brier" else math.sqrt(mean(v)) for _, v in groups) if groups else None
    reference = mean(validation[str(h)] for h, _ in groups) if groups else None
    status = "Insufficient data"
    if groups and min(len(v) for _, v in groups) >= 2:
        status = "Flagged for review" if score > reference else "Within reference"
    results.append(dict(Output=metric, Measure=measure, Error=score, Reference=reference, Status=status))
    print(metric, score, reference, status)

results.append(dict(Output="wind_direction_deg", Measure="Angular MAE", Error=None,
                    Reference=None, Status="Pending alignment of calm-wind exclusions"))
report["metric_reviews"] = results
report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

"""Offline wind speed comparison. Use the earliest evaluated issue per UTC cutoff.

Score only fully reported prospective windows. Overlapping target hours mean
the pairs are correlated. ERA5 is a model reference, not station truth.
"""
import csv
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOUR = timedelta(hours=1)
LAST_EXPLORED = datetime(2026, 12, 9, tzinfo=timezone.utc)
START = datetime(2026, 12, 16, tzinfo=timezone.utc)
METHODS = ("selected_models", "persistence", "previous_day")
CANDIDATES = {
    "Baseline average": (0., .5, .5),
    "Equal thirds": (1/3, 1/3, 1/3),
    "Quarter LSTM": (.25, .375, .375),
}


def date(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timezone required")
    return dt.astimezone(timezone.utc)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))



def blend_mse(errors, predictions, weights):
    """Weighted MSE minus forecast disagreement, on identical target hours."""
    if (len(errors) != 3 or len(predictions) != 3 or len(weights) != 3
            or min(weights) < 0 or not math.isclose(sum(weights), 1.)
            or len({len(p) for p in predictions}) != 1 or not predictions[0]):
        raise ValueError("Invalid blend or unequal windows")
    total = math.fsum(w*e**2 for w,e in zip(weights, errors))
    for i in range(3):
        for j in range(i):
            gap = math.fsum((a-b)**2 for a,b in zip(predictions[i], predictions[j]))
            total -= weights[i]*weights[j]*gap/len(predictions[i])
    if not math.isfinite(total) or total < -1e-9:
        raise ValueError("Inconsistent scores")
    return max(0., total)


def index(records, origin, method):
    result = {}
    for row in records:
        t = date(row["valid_time_utc"])
        if t in result or date(row["prediction_time_utc"]) != origin:
            raise ValueError("Wrong origin or duplicate target")
        if method == "selected_models":
            if row["wind_speed_ms_model"] != "lstm":
                raise ValueError("Wind speed model changed")
        else:
            expected = origin if method == "persistence" else t-24*HOUR
            if date(row["baseline_source_time_utc"]) != expected:
                raise ValueError("Baseline source mismatch")
        value = float(row["wind_speed_ms"])
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid speed")
        result[t] = value
    if set(result) != {origin+i*HOUR for i in range(1,25)}:
        raise ValueError("Expected 24 model horizons")
    return result


def evaluate(origin, issued, path, meta):
    root = path.parents[2]
    for name in ["forecast.csv", "baseline_predictions.csv"]:
        data = (root/name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != meta["input_hashes"][name]:
            raise ValueError(f"Input checksum mismatch in {root}")

    baseline = rows(root/"baseline_predictions.csv")
    frames = [index(rows(root/"forecast.csv"), origin, METHODS[0])]
    frames.extend(index([r for r in baseline if r["baseline"] == m], origin, m)
                  for m in METHODS[1:])
    times = sorted(t for t in frames[0] if t-HOUR >= issued)
    if not times or times[-1] > date(meta["checked_at_utc"]):
        return None
    table = {r["method"]:r for r in rows(path) if r["metric"] == "wind_speed_ms"}
    if any(m not in table or int(table[m]["scored_hours"]) != len(times) for m in METHODS):
        return None
    errors = [float(table[m]["rmse"]) for m in METHODS]
    if not all(math.isfinite(e) and e >= 0 for e in errors):
        raise ValueError("Invalid saved RMSE")
    predictions = [[frame[t] for t in times] for frame in frames]
    return (len(times), *(e*e for e in errors),
            *(blend_mse(errors, predictions, w) for w in CANDIDATES.values()))


def report(label, data):
    if not data:
        print(label, "pending - no complete evaluations")
        return
    count = sum(r[0] for r in data)
    print(label, len(data), "cutoffs,", count, "forecast-hours")
    for i, name in enumerate((*METHODS, *CANDIDATES), 1):
        value = math.sqrt(math.fsum(r[0]*r[i] for r in data)/count)
        print(f"{name:20} {value:.5f} m/s")
    print("Quarter LSTM beats baseline average on", sum(r[6]<r[4] for r in data), "cutoffs")


def main():
    chosen = {}
    for run in sorted(Path("deployment/evaluated_runs").glob("*")):
        paths = sorted(run.glob("evaluations/*/scores.csv"))
        if not paths:
            continue
        path = paths[-1]
        meta = json.loads(path.with_name("evaluation_metadata.json").read_bytes())
        origin = date(meta["input_cutoff_utc"])
        issued = date(meta["forecast_generated_at_utc"])
        if origin not in chosen or issued < chosen[origin][0]:
            chosen[origin] = issued, path, meta
    if not chosen:
        raise SystemExit("Run from the repository root with archived evaluations.")
    past, future = [], []
    for origin, args in sorted(chosen.items()):
        if LAST_EXPLORED < origin < START:
            continue
        result = evaluate(origin, *args)
        if result:
            (past if origin <= LAST_EXPLORED else future).append(result)

    print("Wind speed / ERA5 RMSE. Quarter LSTM uses 37.5% of each baseline.")
    report("Exploratory through Dec 9 00 UTC", past)
    report("Forward check from Dec 16 2026 00 UTC", future)


if __name__ == "__main__":
    main()

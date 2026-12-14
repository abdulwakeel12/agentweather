"""Offline UV comparison. Use the earliest evaluated issue per UTC cutoff.

Score only fully reported prospective windows. Overlapping target hours mean
the pairs are correlated. CAMS is a model reference, not station truth.
"""
import csv
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOUR = timedelta(hours=1)
LAST_EXPLORED = datetime(2026, 12, 9, tzinfo=timezone.utc)
START = datetime(2026, 12, 15, tzinfo=timezone.utc)
WEIGHT = 0.25


def date(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timezone required")
    return dt.astimezone(timezone.utc)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def blend_mse(model, previous, differences, weight=WEIGHT):
    """Recover exact MSE via the squared-error identity on matched pairs."""
    gap = math.fsum(d*d for d in differences) / len(differences)
    mse = weight*model**2 + (1-weight)*previous**2 - weight*(1-weight)*gap
    if not math.isfinite(mse) or mse < -1e-10:
        raise ValueError("Inconsistent matched scores")
    return max(0., mse)


def index(records, origin):
    result = {}
    for row in records:
        t = date(row["valid_time_utc"])
        if t in result or date(row["prediction_time_utc"]) != origin:
            raise ValueError("Duplicate target or wrong origin")
        if "baseline_source_time_utc" in row:
            if date(row["baseline_source_time_utc"]) != t - 24*HOUR:
                raise ValueError("Previous-day timestamp mismatch")
        elif row["uv_index_model"] != "random_forest":
            raise ValueError("UV model changed")
        v = float(row["uv_index"])
        if not math.isfinite(v) or v < 0:
            raise ValueError("Invalid UV")
        result[t] = v
    if set(result) != {origin+i*HOUR for i in range(1, 25)}:
        raise ValueError("Expected 24 model horizons")
    return result


def evaluate(origin, issued, path, meta):
    root = path.parents[2]
    for name in ["forecast.csv", "baseline_predictions.csv"]:
        data = (root/name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != meta["input_hashes"][name]:
            raise ValueError(f"Input checksum mismatch in {root}")
    model = index(rows(root/"forecast.csv"), origin)
    previous = index([r for r in rows(root/"baseline_predictions.csv")
                      if r["baseline"] == "previous_day"], origin)
    times = sorted(t for t in model if t-HOUR >= issued)
    if not times or times[-1] > date(meta["checked_at_utc"]):
        return None
    uv = [r for r in rows(path) if r["metric"] == "uv_index"
          and r["method"] in ("selected_models", "previous_day")]
    if len(uv) != 2 or any(int(r["scored_hours"]) != len(times) for r in uv):
        return None
    errors = {r["method"]: float(r["rmse"]) for r in uv}
    a, b = errors["selected_models"], errors["previous_day"]
    if not all(math.isfinite(x) and x >= 0 for x in (a,b)):
        raise ValueError("Invalid saved error")
    c = blend_mse(a, b, [model[t]-previous[t] for t in times])
    return len(times), a*a, b*b, c


def report(label, data):
    if not data:
        print(label, "pending - no complete evaluations")
        return
    count = sum(r[0] for r in data)
    scores = [math.sqrt(math.fsum(r[0]*r[i] for r in data)/count) for i in (1,2,3)]
    print(label, len(data), "cutoffs,", count, "forecast-hours")
    print("RMSE   forest %.5f   previous day %.5f   blend %.5f" % tuple(scores))
    print("Blend beats previous day on", sum(r[3]<r[2] for r in data), "cutoffs")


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
    print("UV / CAMS. Fixed 25% forest + 75% previous day. Lower RMSE is better.")
    report("Exploratory through Dec 9 00 UTC", past)
    report("Forward check from Dec 15 2026 00 UTC", future)


if __name__ == "__main__":
    main()

"""Artifact-only shadow forecasts. Preserve this v1 formula for historical scoring."""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, UTC
from pathlib import Path

from .temperature_bias import adjust_morning, adjust_temperature

H = timedelta(hours=1)
NAME = "shadow_v1.json"
MODELS = {"uv_index": "random_forest", "temperature_c": "sarimax", "wind_speed_ms": "lstm"}
METHODS = ("selected_models", "persistence", "previous_day")


def timestamp(s):
    value = datetime.fromisoformat(s)
    if value.utcoffset() is None:
        raise ValueError("Missing timezone")
    return value.astimezone(UTC)


def read_csv(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def candidates(metric, t, current, latest, previous):
    if metric == "uv_index":
        return {"uv_blend": .25*current + .75*previous}
    if metric == "temperature_c":
        return {"full_day": adjust_temperature(current, t, model="sarimax"),
                "morning": adjust_morning(current, t, model="sarimax")}
    if metric == "wind_speed_ms":
        avg = (latest + previous)/2
        return {"baseline_average": avg, "quarter_lstm": .25*current + .75*avg}
    raise ValueError("Unknown metric")


def build(run, created):
    log = json.loads((run/"execution_log.json").read_bytes())
    origin = timestamp(log["input_cutoff_utc"])
    issued = timestamp(log["generated_at_utc"])
    if log["run_id"] != run.name or log["status"] != "success" or not origin <= issued <= created:
        raise ValueError("Invalid source run or creation time")
    raw = read_csv(run/"forecast.csv")
    base = read_csv(run/"baseline_predictions.csv")
    frames = {}
    for method in METHODS:
        rows = raw if method == METHODS[0] else [r for r in base if r["baseline"] == method]
        table = {}
        for row in rows:
            t = timestamp(row["valid_time_utc"])
            if t in table or timestamp(row["prediction_time_utc"]) != origin:
                raise ValueError("Duplicate target or inconsistent cutoff")
            if method == METHODS[0]:
                if timestamp(row["generated_at_utc"]) != issued or any(
                        row[m+"_model"] != model for m, model in MODELS.items()):
                    raise ValueError("Source time or model changed")
            else:
                expected = origin if method == "persistence" else t-24*H
                if timestamp(row["baseline_source_time_utc"]) != expected:
                    raise ValueError("Invalid baseline timestamp")
            table[t] = {m: float(row[m]) for m in MODELS}
            if any(not math.isfinite(x) or (x < 0 and m != "temperature_c")
                   for m, x in table[t].items()):
                raise ValueError("Invalid model value")
        if set(table) != {origin+i*H for i in range(1,25)}:
            raise ValueError("Incomplete model horizons")
        frames[method] = table
    forecasts = []
    for t in sorted(frames[METHODS[0]]):
        if t-H < created:
            continue
        for m in MODELS:
            values = {k: frames[k][t][m] for k in METHODS}
            values.update(candidates(m, t, *values.values()))
            forecasts.append(dict(metric=m, target=t.isoformat(), values=values))
    if not forecasts:
        raise ValueError("No complete future intervals")
    return dict(version=1, run_id=run.name, created_at_utc=created.isoformat(),
                hashes={f: digest(run/f) for f in ("forecast.csv", "baseline_predictions.csv", "execution_log.json")},
                forecasts=forecasts)


def generate(root):
    logs = list(root.glob("*/execution_log.json"))
    if len(logs) != 1:
        raise ValueError("Expected one forecast")
    run = logs[0].parent
    data = build(run, datetime.now(UTC))
    with (run/NAME).open("x", encoding="utf-8") as f:
        json.dump(data, f, allow_nan=False, indent=2)
    print("Shadow v1 saved", len(data["forecasts"])//3, "future intervals for", run.name)


def compare(data, rows):
    predictions = {(r["metric"], timestamp(r["target"])):r["values"] for r in data["forecasts"]}
    seen = set()
    errors = defaultdict(list)
    for row in rows:
        if row["method"] != "selected_models" or row["metric"] not in MODELS:
            continue
        key = row["metric"], timestamp(row["valid_time_utc"])
        if key not in predictions:
            continue
        if key in seen:
            raise ValueError("Duplicate reference")
        seen.add(key)
        values = predictions[key]
        if row["scored"].lower() != "true":
            continue
        ref = float(row["reference"])
        if not math.isfinite(ref) or not math.isclose(float(row["prediction"]),values["selected_models"],abs_tol=1e-8):
            raise ValueError("Invalid reference or mismatched prediction")
        for method, value in values.items():
            errors[key[0],method].append(value-ref)
    if seen != predictions.keys():
        raise ValueError("Missing comparison rows")
    summary = []
    for (metric,method),e in sorted(errors.items()):
        summary.append(dict(metric=metric,method=method,n=len(e),
                            rmse=math.sqrt(math.fsum(x*x for x in e)/len(e)),
                            mae=math.fsum(map(abs,e))/len(e)))
    return summary


def score(root):
    count = failed = 0
    for p in root.glob("*/data/experimental_forecasts/*/evaluations/*/comparison_by_target.csv"):
        run = p.parents[2]
        if not (run/NAME).exists():
            continue
        try:
            data = json.loads((run/NAME).read_bytes())
            created = timestamp(data["created_at_utc"])
            meta = json.loads(p.with_name("evaluation_metadata.json").read_bytes())
            if created >= timestamp(meta["checked_at_utc"]) or data != build(run, created):
                raise ValueError("Shadow data failed source verification")
            scores = compare(data, read_csv(p))
            result = dict(run_id=run.name, version=1, shadow_sha256=digest(run/NAME),
                          comparison_sha256=digest(p), scores=scores)
            p.with_name("shadow_scores_v1.json").write_text(
                json.dumps(result, allow_nan=False, indent=2), encoding="utf-8")
            print(run.name, "shadow scores:", len(scores), "metric/method pairs")
            count += 1
        except Exception as exc:
            failed += 1
            print("Shadow comparison failed",run.name,type(exc).__name__,str(exc))
    print("Shadow evaluations:", count, "failed:", failed)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["generate","score"])
    args = parser.parse_args()
    if args.mode == "generate":
        generate(Path("data/experimental_forecasts"))
    else:
        score(Path("evaluation-work"))

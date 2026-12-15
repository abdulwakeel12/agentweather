"""Score saved supplemental intervals only. No training or dashboard writes."""
import argparse
import hashlib
import json
import math
import zipfile
from pathlib import Path

import pandas as pd
import evaluate_experimental as base

H = pd.Timedelta(hours=1)
NAME = "horizon_shadow_v1.json"
METRICS = "temperature_c humidity_pct us_aqi wind_speed_ms precipitation_mm uv_index rain_probability wind_direction_deg".split()


def stamp(x):
    return pd.Timestamp(x).tz_convert("UTC")


def validate(run, read):
    data = json.loads(read(NAME))
    if data["version"] != 1 or data["replay"] is not False or data["run_id"] != run:
        raise ValueError("Invalid or replayed run")
    for name in ("execution_log.json", "forecast.csv", "input_history.csv", "report_metadata.json"):
        if hashlib.sha256(read(name)).hexdigest() != data["hashes"][name]:
            raise ValueError("Checksum mismatch " + name)
    log = json.loads(read("execution_log.json"))
    window = json.loads(read("report_metadata.json"))["future_window"]
    tail = window.get("seven_day_tail", window["tail"])
    origin = stamp(log["input_cutoff_utc"])
    issued = stamp(log["generated_at_utc"])
    created = stamp(data["created_at_utc"])
    if (log["run_id"] != run or log["status"] != "success" or
            origin != stamp(data["input_cutoff_utc"]) or issued != stamp(data["issued_at_utc"]) or
            not origin <= issued <= origin + 3*H or not issued <= created):
        raise ValueError("Invalid issuance")
    ends = pd.date_range(origin + 25*H, issued.ceil("h") + 24*H, freq="h")
    rows = data["rows"]
    for row, saved, end, published in zip(rows, tail, ends, window["tail"], strict=True):
        if (stamp(row["target"]) != end or stamp(saved["valid_time_utc"]) != end or
                row["lead"]*H != end-origin or created > end-H):
            raise ValueError("Late or mismatched target")
        for key in METRICS:
            if "seven_day_tail" in window and (published["valid_time_utc"] != saved["valid_time_utc"]
                                               or row["candidate"][key] != published[key]):
                raise ValueError("Changed extended prediction")
            if row["seven_day"][key] != saved[key]:
                raise ValueError("Changed baseline")
            for method in ("candidate", "seven_day"):
                x = row[method][key]
                if key == "wind_direction_deg" and x is None:
                    continue
                if not math.isfinite(x) or (key == "rain_probability" and not 0 <= x <= 1):
                    raise ValueError("Invalid prediction")
    return rows


def loss(key, a, b, ref):
    if key == "wind_direction_deg":
        if a is None or b is None or not ref.get("wind_speed_ms", 0) > 0:
            return None
    y = ref.get("rain_mm" if key == "rain_probability" else key)
    if y is None or not math.isfinite(y):
        return None
    if key == "rain_probability":
        y = float(y >= 0.1)
    def squared(x):
        delta = x-y
        if key == "wind_direction_deg":
            delta = (delta+180) % 360-180
        return delta**2
    return dict(reference=y, candidate_sq=squared(a), seven_day_sq=squared(b))


def score(root, now):
    out = root / "horizon_scores"
    out.mkdir(exist_ok=True)
    pairs = []
    for path in root.glob("*/data/experimental_forecasts/*/" + NAME):
        run = path.parent
        rows = validate(run.name, lambda n: (run/n).read_bytes())
        pairs.extend((run.name, r) for r in rows)
    times = pd.DatetimeIndex(sorted({stamp(r["target"]) for _, r in pairs if stamp(r["target"]) <= now}))
    refs = {}
    failures = []
    if len(times):
        for name, url, fields, opts in [
            ("era5", "https://archive-api.open-meteo.com/v1/archive", base.WEATHER,
             dict(models="era5", temperature_unit="celsius", wind_speed_unit="ms", precipitation_unit="mm")),
            ("cams", "https://air-quality-api.open-meteo.com/v1/air-quality", base.AIR, dict(domains="cams_global")),
        ]:
            try:
                frame = base.fetch_reference(name, url, fields, opts, times, out)
                for t, values in frame.iterrows():
                    refs.setdefault(t, {}).update(values.to_dict())
            except Exception as exc:
                failures.append(name + ": " + str(exc))
    results = []
    for run, row in pairs:
        t = stamp(row["target"])
        a, b = row["candidate"], row["seven_day"]
        for key in METRICS:
            value = loss(key, a[key], b[key], refs.get(t, {}))
            status = "scored" if value else "pending"
            if key == "wind_direction_deg" and (
                    min(a["wind_speed_ms"], b["wind_speed_ms"]) <= 0 or
                    None in (a[key], b[key]) or refs.get(t, {}).get("wind_speed_ms") == 0):
                status, value = "excluded", None
            results.append(dict(run=run, target=t.isoformat(), lead=row["lead"], metric=key,
                                candidate=a[key], seven_day=b[key], status=status, **(value or {})))
    summary = []
    for lead, key in sorted({(r["lead"], r["metric"]) for r in results}):
        group = [r for r in results if r["metric"] == key and r["lead"] == lead and r["status"] == "scored"]
        if group:
            rain = key == "rain_probability"
            s = dict(lead=lead, metric=key, n=len(group), measure="Brier" if rain else "RMSE")
            for method in ("candidate", "seven_day"):
                mse = math.fsum(r[method+"_sq"] for r in group)/len(group)
                s[method] = mse if rain else math.sqrt(mse)
            summary.append(s)
    report = dict(checked_at=now.isoformat(), failures=failures, summary=summary, rows=results)
    (out/"scores.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")
    print(len(pairs), "extended intervals", {k: sum(r["status"] == k for r in results)
                                           for k in ("scored", "pending", "excluded")})
    if failures:
        raise RuntimeError(str(failures))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check")
    args = parser.parse_args()
    if args.check:
        with zipfile.ZipFile(args.check) as z:
            path, = [Path(n) for n in z.namelist() if n.endswith("/"+NAME)]
            rows = validate(path.parent.name, lambda n: z.read((path.parent/n).as_posix()))
            print("Verified leads", [r["lead"] for r in rows], "offline, unscored")
    else:
        score(Path("evaluation-work"), pd.Timestamp.now(tz="UTC"))

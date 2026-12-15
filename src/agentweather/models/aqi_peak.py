"""Offline or artifact-only AQI threshold experiment. No alert dispatch."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

H = pd.Timedelta(hours=1)
LIMIT = 151
TRIGGER = 0.10  # fixed diagnostic operating point, uncalibrated
COLS = ["us_aqi", "pm2_5_ug_m3", "pm10_ug_m3"]


def inputs(read):
    log = json.loads(read("execution_log.json"))
    raw = read("input_history.csv")
    if log["status"] != "success" or hashlib.sha256(raw).hexdigest() != log["input_history_sha256"]:
        raise ValueError("Invalid history or unsuccessful forecast")
    d = pd.read_csv(io.BytesIO(raw), low_memory=False)
    d.index = pd.to_datetime(d.hour_utc, utc=True)
    origin = pd.Timestamp(log["input_cutoff_utc"]).tz_convert("UTC")
    issue = pd.Timestamp(log["generated_at_utc"]).tz_convert("UTC")
    if not (origin == origin.floor("h") and origin <= issue <= origin + 3*H
            and d.index.equals(pd.date_range(end=origin, periods=len(d), freq="h"))):
        raise ValueError("Invalid timing or discontinuous history")
    fetched = pd.to_datetime(d.air_retrieved_at_utc, utc=True, format="mixed")
    if fetched.isna().any() or (fetched > issue).any():
        raise ValueError("Inputs unavailable at issue")
    if not np.isfinite(d[COLS].to_numpy(float)).all() or (d[COLS] < 0).any().any():
        raise ValueError("Missing or invalid inputs")
    return log, d[COLS], origin, issue


def features(d):
    blocks = [d] + [d - d.shift(n) for n in (1, 3, 6, 24)]
    blocks += [d.rolling(n).mean() for n in (6, 24, 72)]
    angle = d.index.tz_convert("Asia/Karachi").hour.to_numpy() * np.pi / 12
    return np.column_stack([*blocks, np.cos(angle), np.sin(angle)])


def predict(x, aqi, stop, anchors, lead):
    # Training labels never extend beyond stop. No random split.
    if not 1 <= lead <= 27 or stop >= len(x) or min(anchors) < stop:
        raise ValueError("Invalid lead or split")
    train = np.arange(71, stop - lead + 1)
    y = aqi[train + lead] >= LIMIT
    if y.sum() < 20 or (~y).sum() < 20:
        raise ValueError("Insufficient examples")
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))
    model.fit(x[train], y)
    return model.predict_proba(x[anchors])[:, 1], int(y.sum())


def generate(read, replay=False):
    log, d, origin, issued = inputs(read)
    x, a = features(d), d.us_aqi.to_numpy()
    rows = []
    for end in pd.date_range(issued.ceil("h") + H, periods=24, freq="h"):
        lead = int((end-origin)/H)
        p, positives = predict(x, a, len(a)-1, [len(a)-1], lead)
        rows.append(dict(target=end.isoformat(), lead=lead, probability=float(p[0]),
                         flag=bool(p[0] >= TRIGGER), training_positives=positives))
    now = pd.Timestamp.now(tz="UTC")
    if not replay and not issued <= now <= pd.Timestamp(rows[0]["target"]) - H:
        raise ValueError("Late generation, discard shadow")
    return dict(version=1, replay=replay, created=now.isoformat(), run_id=log["run_id"],
                input_hash=log["input_history_sha256"], issued=issued.isoformat(),
                cutoff=origin.isoformat(), threshold=LIMIT, trigger=TRIGGER,
                calibrated=False, last_aqi=float(a[-1]), rows=rows)


def backtest(read):
    _, d, _, _ = inputs(read)
    x, a = features(d), d.us_aqi.to_numpy()
    stop = d.index.get_loc(pd.Timestamp("2026-08-31 23:00Z"))
    parts = []
    for lead in range(3, 27):
        anchors = np.arange(stop+1, len(a)-lead)
        prob, _ = predict(x, a, stop, anchors, lead)
        parts.append(pd.DataFrame(dict(target=d.index[anchors+lead], lead=lead,
                                      probability=prob, actual=a[anchors+lead] >= LIMIT,
                                      persistence=a[anchors] >= LIMIT)))
    return pd.concat(parts, ignore_index=True)


def summary(t):
    y = t.actual
    for name, p in (("logistic", t.probability >= TRIGGER), ("persistence", t.persistence)):
        print(name, "pairs", len(t), "positive hours", t.loc[y, "target"].nunique(),
              "hits", int((p & y).sum()), "misses", int((~p & y).sum()),
              "false flags", int((p & ~y).sum()), "hit hours", t.loc[p & y, "target"].nunique())


def score(packets, references, checked):
    """Use one later CAMS export. Ignore replay runs and unelapsed targets."""
    if references.index.has_duplicates or references.index.tz is None or checked.tzinfo is None:
        raise ValueError("Expected unique dated references")
    seen, rows = set(), []
    for item in packets:
        if (item["version"] != 1 or item["replay"] is not False or item["threshold"] != LIMIT
                or item["trigger"] != TRIGGER or len(item["rows"]) != 24):
            raise ValueError("Incompatible or replayed packet")
        rid = item["run_id"]
        if rid in seen:
            raise ValueError("Duplicate run")
        seen.add(rid)
        issue = pd.Timestamp(item["issued"])
        cutoff = pd.Timestamp(item["cutoff"])
        if not cutoff <= issue <= pd.Timestamp(item["created"]) <= issue.ceil("h"):
            raise ValueError("Invalid creation time")
        for i, r in enumerate(item["rows"], 1):
            end = issue.ceil("h") + i*H
            p = r["probability"]
            if (pd.Timestamp(r["target"]) != end or end - cutoff != r["lead"]*H
                    or not 0 <= p <= 1 or r["flag"] != (p >= TRIGGER)):
                raise ValueError("Invalid shadow row")
            value = references.get(end, np.nan)
            if end <= checked and np.isfinite(value) and value >= 0:
                rows.append(dict(run=rid, target=end, lead=r["lead"], probability=p,
                                 actual=value >= LIMIT, persistence=item["last_aqi"] >= LIMIT))
    print("Pending or unavailable:", 24*len(seen)-len(rows))
    return pd.DataFrame(rows)


def score_folder(folder, csv):
    packets = []
    for path in sorted(folder.glob("experimental-test-*.zip")):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if not n.endswith("/aqi_peak_shadow_v1.json"):
                    continue
                packet = json.loads(z.read(n))
                prefix = n.rsplit("/", 1)[0]
                log, d, origin, issued = inputs(lambda name: z.read(prefix + "/" + name))
                if (log["run_id"] != packet["run_id"] or packet["input_hash"] != log["input_history_sha256"]
                        or origin != pd.Timestamp(packet["cutoff"]) or issued != pd.Timestamp(packet["issued"])
                        or packet["last_aqi"] != d.us_aqi.iloc[-1]):
                    raise ValueError("Packet does not match its forecast")
                packets.append(packet)
    if not packets:
        raise ValueError("No prospective AQI artifacts found")
    ref = pd.read_csv(csv)
    ref.index = pd.to_datetime(ref.valid_time_utc, utc=True)
    t = score(packets, ref.us_aqi, pd.Timestamp.now(tz="UTC"))
    if len(t):
        summary(t)
        if (~t.persistence).any():
            print("Below threshold at cutoff")
            summary(t[~t.persistence])


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--score", type=Path, nargs=2)
    group.add_argument("--replay", type=Path)
    group.add_argument("--backtest", type=Path)
    args = parser.parse_args()
    if args.score:
        return score_folder(*args.score)
    if args.replay or args.backtest:
        with zipfile.ZipFile(args.replay or args.backtest) as z:
            prefix, = [n[:-len("input_history.csv")] for n in z.namelist() if n.endswith("/input_history.csv")]
            def read(name):
                return z.read(prefix + name)
            if args.replay:
                print(json.dumps(generate(read, True), indent=2))
            else:
                t = backtest(read)
                for label, part in [("All", t), ("Below 151 at cutoff", t[~t.persistence]),
                                    ("At least 151 at cutoff", t[t.persistence])]:
                    print(label)
                    summary(part)
        return
    path, = Path("data/experimental_forecasts").glob("*/execution_log.json")
    result = generate(lambda name: (path.parent / name).read_bytes())
    if path.parent.name != result["run_id"]:
        raise ValueError("Run mismatch")
    with (path.parent / "aqi_peak_shadow_v1.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, allow_nan=False, indent=2)
    print("Saved 24 experimental AQI probabilities. No alerts or promotion.")


if __name__ == "__main__":
    main()

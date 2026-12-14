"""Store drift events from a saved monitoring or model-review report."""
import argparse
import hashlib
import json
import math
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

GROUP = "aw_drift_log"
TEXT = ["event_id", "source_id", "metric", "drift_type", "measure", "action", "details"]
NUM = ["score", "threshold"]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def events(report):
    model = "metric_reviews" in report
    source = report["source_sha256"] if model else report["agent_run_id"]
    stamp = datetime.fromisoformat(
        report["time_utc"] if model else report["generated_at_utc"]
    )
    if not source or stamp.tzinfo is None:
        raise ValueError("Missing report identity or timezone.")
    kind = "model_error" if model else "input_distribution"
    rows = {}

    def add(metric, measure, score, threshold, action, details):
        for value in (score, threshold):
            if value is not None and (
                type(value) not in (int, float) or not math.isfinite(value)
            ):
                raise ValueError(f"Invalid numeric value for {metric}/{measure}")
        key = digest([source, kind, metric, measure])
        if key in rows:
            raise ValueError(f"Duplicate event for {metric}/{measure}")
        rows[key] = {
            "event_id": key,
            "source_id": source,
            "metric": metric,
            "drift_type": kind,
            "measure": measure,
            "score": score,
            "threshold": threshold,
            "action": action,
            "event_time": stamp.astimezone(UTC).isoformat(timespec="milliseconds"),
            "details": canonical(details),
        }

    if model:
        for row in report["metric_reviews"]:
            add(row["Output"], row["Measure"], row["Error"], row["Reference"],
                row["Status"], {"retraining_triggered": report["retraining_triggered"]})
    else:
        rules = report["screening_rules"]
        for row in report["metric_results"]:
            for measure in ("absolute_standardized_mean_shift", "outside_training_range_fraction"):
                score = row[measure]
                threshold = rules[measure + "_gte"]
                if score is None:
                    action = "Insufficient data"
                elif score >= threshold:
                    action = "Flagged for review"
                else:
                    action = "Within reference"
                add(row["metric"], measure, score, threshold, action, {
                    "reasons": row["reasons"],
                    "metric_flag": row["screening_flag"],
                    "report_status": report["status"],
                    "quality_passed": report["quality_passed"],
                })

    if not rows:
        raise ValueError("No drift checks in report.")
    return [rows[key] for key in sorted(rows)]


def store(rows, folder):
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "history.sqlite3")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        for row in rows:
            body = canonical(row)
            key = row["event_id"]
            db.execute("INSERT OR IGNORE INTO events VALUES (?, ?)", (key, body))
            saved, = db.execute("SELECT body FROM events WHERE id = ?", (key,)).fetchone()
            if saved != body:
                raise ValueError(f"Conflicting content for existing event {key}")
    batch = folder / (digest(rows) + ".jsonl")
    batch.write_text("".join(canonical(row) + "\n" for row in rows), encoding="utf-8")
    return batch


def upload(rows):
    import pandas as pd
    from hsfs.feature import Feature

    from sync_retraining_snapshot import connect, read_with_retry

    fs = connect()
    frame = pd.DataFrame(rows)
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True)
    for col in NUM:
        frame[col] = frame[col].astype(float)

    def missing(group):
        query = group.select_all().filter(group["source_id"] == rows[0]["source_id"])
        actual = read_with_retry(query, GROUP)
        if actual.event_id.duplicated().any():
            raise ValueError("Duplicate remote drift event IDs.")
        expected = frame.set_index("event_id")
        for record in actual.to_dict("records"):
            row = expected.loc[record["event_id"]]
            for col in TEXT[1:] + NUM:
                a, b = record[col], row[col]
                if pd.isna(a) and pd.isna(b):
                    continue
                if pd.isna(a) or pd.isna(b) or a != b:
                    raise ValueError(f"Stored drift event differs in {col}")
            if pd.to_datetime(record["event_time"], utc=True) != row["event_time"]:
                raise ValueError("Stored drift timestamp differs.")
        return frame.loc[~frame.event_id.isin(actual.event_id)]

    if any(g.name == GROUP and int(g.version) == 1 for g in fs.get_feature_groups()):
        group = fs.get_feature_group(name=GROUP, version=1)
        pending = missing(group)
    else:
        group = fs.create_feature_group(
            name=GROUP, version=1, primary_key=["event_id"], event_time="event_time",
            online_enabled=False, time_travel_format="HUDI",
            statistics_config={"enabled": False},
            features=[Feature(c, type="string") for c in TEXT]
            + [Feature(c, type="double") for c in NUM]
            + [Feature("event_time", type="timestamp")],
        )
        pending = frame

    if len(pending):
        group.insert(pending, operation="upsert", wait=True)
    if len(missing(fs.get_feature_group(name=GROUP, version=1))):
        raise ValueError("Remote read-back incomplete.")
    print("Verified Hopsworks rows:", len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/drift_log"))
    parser.add_argument("--upload", action="store_true")
    args = parser.parse_args()
    rows = events(json.loads(args.report.read_text(encoding="utf-8-sig")))
    path = store(rows, args.output)
    print(f"Verified {len(rows)} local drift records: {path}")
    if args.upload:
        upload(rows)


if __name__ == "__main__":
    main()

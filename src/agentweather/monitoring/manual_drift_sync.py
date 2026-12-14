"""Preview and manually synchronize verified drift records."""
import argparse
import json
from pathlib import Path
from src.agentweather.monitoring import drift_log as log


def run(path, confirm=None):
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]

    if not rows or len({r["source_id"] for r in rows}) != 1:
        raise ValueError("Expected one nonempty source batch.")

    if len({r["event_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate event.")

    for row in rows:
        if set(row) != set(log.TEXT + log.NUM + ["event_time"]):
            raise ValueError("Unexpected fields.")

        if row["drift_type"] not in ("model_error", "input_distribution"):
            raise ValueError("Unexpected drift type.")

        expected = log.digest([
            row["source_id"],
            row["drift_type"],
            row["metric"],
            row["measure"]
        ])

        if row["event_id"] != expected:
            raise ValueError("Invalid event identity.")

    key = log.digest(rows)

    if path.name != key + ".jsonl":
        raise ValueError("Batch content differs from filename.")

    print("Batch:", key)
    print("Destination: aw_drift_log v1")
    print("Records:", len(rows))

    for row in rows:
        print(
            row["metric"],
            row["measure"],
            row["score"],
            row["threshold"],
            row["action"]
        )

    if confirm is None:
        print("PREVIEW ONLY - no Hopsworks connection or writes.")
        return

    if confirm != key:
        raise ValueError("Confirmation does not match batch.")

    log.upload(rows)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )
    parser.add_argument("batch", type=Path)
    parser.add_argument("--confirm")
    args = parser.parse_args()
    run(args.batch, args.confirm)


if __name__ == "__main__":
    main()

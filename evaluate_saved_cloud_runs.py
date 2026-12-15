"""Evaluate a bounded batch of older cloud runs and prepare dashboard files."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

from evaluate_experimental import METRICS


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("Timestamp must include a timezone.")
    return result.astimezone(UTC)


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def verify_scores(folder, run_dir):
    metadata = read_json(folder / "evaluation_metadata.json")
    hashes = {
        name: hashlib.sha256((run_dir / name).read_bytes()).hexdigest()
        for name in ("forecast.csv", "baseline_predictions.csv")
    }
    if metadata["input_hashes"] != hashes:
        raise ValueError("Evaluation hashes differ from the forecast files.")
    scores = pd.read_csv(folder / "scores.csv")
    expected = {(metric, method) for metric in METRICS for method in
                ("selected_models", "persistence", "previous_day")}
    if len(scores) != len(expected) or set(zip(scores.metric, scores.method)) != expected:
        raise ValueError("Incomplete or duplicate evaluation score rows.")
    counts = scores[["eligible_elapsed_hours", "reference_pending_hours",
                     "excluded_other_hours", "scored_hours"]]
    if counts.isna().any().any() or not ((counts >= 0) & (counts <= 24)).all().all():
        raise ValueError("Invalid score counts.")
    if not counts.eq(counts.round()).all().all():
        raise ValueError("Score counts must be integers.")
    if not scores.eligible_elapsed_hours.eq(
        scores.reference_pending_hours + scores.excluded_other_hours + scores.scored_hours
    ).all():
        raise ValueError("Evaluation counts do not balance.")
    return metadata, bool(scores.reference_pending_hours.eq(0).all())


def evaluate_one(run, repository, destination, workspace):
    workflow_id = run["id"]
    attempt = run["run_attempt"]
    downloaded = workspace / str(workflow_id)
    downloaded.mkdir()
    artifact = f"experimental-test-{workflow_id}-{attempt}"
    subprocess.run([
        "gh", "run", "download", str(workflow_id), "--repo", repository,
        "--name", artifact, "--dir", str(downloaded),
    ], check=True)
    runs = downloaded / "data/experimental_forecasts"
    logs = list(runs.glob("*/execution_log.json"))
    if len(logs) != 1:
        raise ValueError("Expected exactly one forecast run in the artifact.")
    run_dir = logs[0].parent
    log = read_json(logs[0])
    cutoff = timestamp(log["input_cutoff_utc"])
    if cutoff + timedelta(hours=24) > datetime.now(UTC):
        raise ValueError("The full forecast target period has not elapsed yet.")

    # Reuse the existing forecast and input-history verification. This writes
    # only into a temporary directory, never the live latest-forecast folder.
    with tempfile.TemporaryDirectory() as temporary:
        validation = Path(temporary) / "deployment/cloud_data"
        subprocess.run([
            sys.executable, "publish_dashboard_results.py", "--runs", str(runs),
            "--destination", str(validation), "--verify-forecast-only",
        ], check=True)

    subprocess.run([
        sys.executable, "evaluate_experimental.py", "--run", str(run_dir),
    ], check=True)
    folders = sorted((run_dir / "evaluations").glob("*/scores.csv"))
    if not folders:
        raise ValueError("Evaluation produced no scores file.")
    evaluation = folders[-1].parent
    metadata, complete = verify_scores(evaluation, run_dir)
    prepared = workspace / "prepared" / run_dir.name
    prepared.mkdir(parents=True)
    names = ["forecast.csv", "baseline_predictions.csv", "execution_log.json"]
    for name in names:
        shutil.copy2(run_dir / name, prepared / name)
    evaluation_target = prepared / "evaluations" / evaluation.name
    evaluation_target.mkdir(parents=True)
    for name in ("evaluation_metadata.json", "scores.csv", "timing.csv"):
        shutil.copy2(evaluation / name, evaluation_target / name)
    from alert_quality import publish
    publish(evaluation, run_dir, evaluation_target)
    files = {
        path.relative_to(prepared).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in prepared.rglob("*") if path.is_file()
    }
    manifest = {
        "run_id": run_dir.name,
        "source_workflow_run": workflow_id,
        "source_workflow_attempt": attempt,
        "generated_at_utc": log["generated_at_utc"],
        "checked_at_utc": metadata["checked_at_utc"],
        "all_references_available": complete,
        "files": files,
    }
    (prepared / "publication.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    target = destination / run_dir.name
    if target.exists():
        previous = read_json(target / "publication.json")
        if previous["run_id"] != run_dir.name:
            raise ValueError("Refusing to replace an unmanaged evaluation folder.")
        shutil.rmtree(target)
    shutil.copytree(prepared, target)
    return manifest


MIN_AGE_DAYS = 2
MAX_AGE_DAYS = 21
PENDING_MIN_AGE_DAYS = 7
RECHECK_HOURS = 24
BATCH_SIZE = 16
MAX_PAGES = 10


def list_successful_runs(repository, now):
    """Fetch multiple pages without silently truncating history."""
    oldest_day = (
        now - timedelta(days=MAX_AGE_DAYS)
    ).strftime("%Y-%m-%d")

    records = {}

    for page in range(1, MAX_PAGES + 1):
        endpoint = (
            f"repos/{repository}/actions/workflows/"
            "test_experimental_forecast.yml/runs"
            f"?branch=main&status=success&per_page=100&page={page}"
            f"&created=%3E%3D{oldest_day}"
        )

        payload = json.loads(gh("api", endpoint))
        runs = payload["workflow_runs"]

        for run in runs:
            key = (run["id"], run["run_attempt"])
            records[key] = run

        if len(runs) < 100:
            return list(records.values())

    raise RuntimeError(
        "Workflow history reached the pagination limit. "
        "Narrow the API date filter before evaluating; "
        "no partial batch was selected."
    )


def select_runs(runs, saved, now):
    new_runs = []
    pending_runs = []
    deferred = 0

    for run in runs:
        if (
            run["head_branch"] != "main"
            or run["status"] != "completed"
            or run["conclusion"] != "success"
        ):
            continue

        created = timestamp(run["created_at"])
        age = now - created

        if not (
            timedelta(days=MIN_AGE_DAYS)
            <= age
            <= timedelta(days=MAX_AGE_DAYS)
        ):
            continue

        key = (run["id"], run["run_attempt"])
        previous = saved.get(key)

        if previous is None:
            # Older forecasts are more likely to have references.
            new_runs.append((created, run["id"], run))
            continue

        if previous["all_references_available"]:
            continue

        last_check = timestamp(previous["checked_at_utc"])

        if (
            age < timedelta(days=PENDING_MIN_AGE_DAYS)
            or now - last_check < timedelta(hours=RECHECK_HOURS)
        ):
            deferred += 1
            continue

        pending_runs.append(
            (last_check, created, run["id"], run)
        )

    new_runs.sort(key=lambda item: item[:2])
    pending_runs.sort(key=lambda item: item[:3])

    new_queue = [item[-1] for item in new_runs]
    pending_queue = [item[-1] for item in pending_runs]

    # Eight slots per queue when both contain enough work.
    # Unused slots are available to the other queue.
    selected = []
    new_index = 0
    pending_index = 0

    while len(selected) < BATCH_SIZE:
        added = False

        if pending_index < len(pending_queue):
            selected.append(pending_queue[pending_index])
            pending_index += 1
            added = True

        if (
            len(selected) < BATCH_SIZE
            and new_index < len(new_queue)
        ):
            selected.append(new_queue[new_index])
            new_index += 1
            added = True

        if not added:
            break

    counts = {
        "new_candidates": len(new_queue),
        "pending_candidates": len(pending_queue),
        "pending_deferred": deferred,
        "selected_new": new_index,
        "selected_pending": pending_index,
    }

    return selected, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination",
        type=Path,
        required=True,
    )
    args = parser.parse_args()

    destination = args.destination.resolve()

    if (
        destination.name != "evaluated_runs"
        or destination.parent.name != "deployment"
    ):
        raise ValueError(
            "Destination must be deployment/evaluated_runs."
        )

    destination.mkdir(parents=True, exist_ok=True)

    workspace = Path("evaluation-work")
    workspace.mkdir(exist_ok=True)

    repository = os.environ["GITHUB_REPOSITORY"]
    now = datetime.now(UTC)

    saved = {}

    for path in destination.glob("*/publication.json"):
        record = read_json(path)

        key = (
            record["source_workflow_run"],
            record["source_workflow_attempt"],
        )
        saved[key] = record

    runs = list_successful_runs(repository, now)
    selected, counts = select_runs(runs, saved, now)

    report = {
        "checked_at_utc": now.isoformat(),
        "window_days": [MIN_AGE_DAYS, MAX_AGE_DAYS],
        "pending_min_age_days": PENDING_MIN_AGE_DAYS,
        "recheck_hours": RECHECK_HOURS,
        "batch_size": BATCH_SIZE,
        "workflow_runs_fetched": len(runs),
        **counts,
        "results": [],
        "failures": [],
    }

    print(
        "Evaluation selection:",
        json.dumps(counts),
        flush=True,
    )
    print(
        f"Selected {len(selected)} runs; maximum {BATCH_SIZE}.",
        flush=True,
    )

    for run in selected:
        try:
            result = evaluate_one(
                run,
                repository,
                destination,
                workspace,
            )

            report["results"].append(result)

            print(
                "Prepared evaluation:",
                result["run_id"],
                flush=True,
            )

        except Exception as error:  # noqa: BLE001
            reference_timeout = (
                isinstance(error, subprocess.CalledProcessError)
                and error.returncode == 75
                and isinstance(error.cmd, (list, tuple))
                and len(error.cmd) > 1
                and error.cmd[1] == "evaluate_experimental.py"
            )

            entry = {
                "workflow_run": run["id"],
                "error": str(error),
            }

            if reference_timeout:
                report.setdefault("deferred_runs", []).append(entry)

                print(
                    f"::warning::Evaluation deferred for {run['id']}: "
                    "reference API timed out after retries. "
                    "This run remains eligible for a later attempt.",
                    flush=True,
                )
            else:
                report["failures"].append(entry)

                print(
                    f"Evaluation failed for {run['id']}: {error}",
                    flush=True,
                )

    (workspace / "evaluation_batch.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    if not selected:
        print(
            "No eligible new or pending runs need evaluation now."
        )

    if report["failures"]:
        raise SystemExit(
            "Evaluation batch failed due to a non-timeout error; "
            "see evaluation_batch.json."
        )

    deferred_runs = report.get("deferred_runs", [])

    if deferred_runs and not report["results"]:
        raise SystemExit(
            "No evaluations completed. Reference requests timed out; "
            "see evaluation_batch.json."
        )

    if deferred_runs:
        print(
            f"::warning::Publishing {len(report['results'])} "
            f"verified evaluations. {len(deferred_runs)} evaluations "
            "were deferred because reference requests timed out.",
            flush=True,
        )


if __name__ == "__main__":
    main()
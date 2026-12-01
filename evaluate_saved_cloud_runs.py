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
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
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
            "--destination", str(validation),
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    destination = args.destination.resolve()
    if destination.name != "evaluated_runs" or destination.parent.name != "deployment":
        raise ValueError("Destination must be deployment/evaluated_runs.")
    destination.mkdir(parents=True, exist_ok=True)
    workspace = Path("evaluation-work")
    workspace.mkdir(exist_ok=True)
    repository = os.environ["GITHUB_REPOSITORY"]
    now = datetime.now(UTC)
    payload = json.loads(gh(
        "api", f"repos/{repository}/actions/workflows/test_experimental_forecast.yml/runs"
        "?branch=main&status=success&per_page=100"
    ))
    saved = {}
    for path in destination.glob("*/publication.json"):
        record = read_json(path)
        saved[(record["source_workflow_run"], record["source_workflow_attempt"])] = record
    candidates = []
    for run in payload["workflow_runs"]:
        if (run["head_branch"] != "main" or run["status"] != "completed"
                or run["conclusion"] != "success"):
            continue
        age = now - timestamp(run["created_at"])
        if not timedelta(days=2) <= age <= timedelta(days=7):
            continue
        previous = saved.get((run["id"], run["run_attempt"]))
        if previous and previous["all_references_available"]:
            continue
        last_check = timestamp(previous["checked_at_utc"]) if previous else datetime.min.replace(tzinfo=UTC)
        candidates.append((last_check, -run["id"], run))
    # Bounded work: unprocessed runs first, then least recently checked pending runs.
    candidates.sort(key=lambda item: item[:2])
    report = {"checked_at_utc": now.isoformat(), "window_days": [2, 7],
              "candidate_count": len(candidates), "results": [], "failures": []}
    for _, _, run in candidates[:3]:
        try:
            result = evaluate_one(run, repository, destination, workspace)
            report["results"].append(result)
            print("Prepared evaluation:", result["run_id"], flush=True)
        except Exception as error:
            report["failures"].append({"workflow_run": run["id"], "error": str(error)})
            print(f"Evaluation failed for {run['id']}: {error}", flush=True)
    (workspace / "evaluation_batch.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    if not candidates:
        print("No unevaluated or reference-pending runs in the 2–7 day window.")
    if report["failures"]:
        # No commit happens on any batch failure. Logs/raw responses remain artifacts.
        raise SystemExit("Evaluation batch failed; see evaluation_batch.json.")


if __name__ == "__main__":
    main()

"""Decide once per drift batch. Only GitHub Actions can start training."""
import argparse
import json
import math
import os
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zipfile import ZipFile

from src.agentweather.monitoring.drift_log import digest

BRANCH = "agentweather-drift-state"
RIDGE = {"us_aqi", "temperature_c", "humidity_pct", "uv_index",
         "precipitation_mm", "wind_speed_ms"}


def load(path):
    if path.suffix == ".zip":
        with ZipFile(path) as archive:
            name, = [n for n in archive.namelist() if n.endswith(".jsonl")]
            content = archive.read(name).decode("utf-8-sig")
    else:
        content = path.read_text(encoding="utf-8-sig")
    return [json.loads(line) for line in content.splitlines() if line.strip()]


def decide(rows, history, mode, now):
    source, = {row["source_id"] for row in rows}
    kind, = {row["drift_type"] for row in rows}
    stamp, = {datetime.fromisoformat(row["event_time"]) for row in rows}
    if not source or stamp.tzinfo is None or kind not in ("model_error", "input_distribution"):
        raise ValueError("Invalid drift batch")
    ids = set()
    flags = set()
    eligible = set()
    for row in rows:
        metric = row["metric"]
        key = digest([source, kind, metric, row["measure"]])
        if key != row["event_id"] or key in ids:
            raise ValueError("Invalid or duplicate event ID")
        ids.add(key)
        if row["action"] != "Flagged for review":
            continue
        flags.add(metric)
        score, ref = row["score"], row["threshold"]
        if not all(type(v) in (int, float) and math.isfinite(v) and v >= 0
                   for v in (score, ref)):
            raise ValueError("Invalid flagged score or reference")
        if metric not in RIDGE:
            continue
        if kind == "model_error":
            if row["measure"] == "RMSE" and ref > 0 and score >= 1.5 * ref:
                eligible.add(metric)
        elif score >= ref and json.loads(row["details"])["quality_passed"] is True:
            eligible.add(metric)

    batch = digest([kind, source])
    result = dict(batch=batch, event_ids=sorted(ids), flagged=sorted(flags),
                  qualifying=sorted(eligible), time=now.isoformat(), train=False)
    if batch in history["seen"]:
        result["decision"] = "duplicate"
        return result
    if len(eligible) < 2:
        decision = "monitor"
    elif mode == "frozen":
        decision = "deferred_compute_frozen"
    elif mode == "disabled":
        decision = "disabled"
    elif mode != "enabled":
        raise ValueError("Unknown training mode")
    elif not timedelta(0) <= now - stamp < timedelta(hours=24):
        decision = "outside_freshness_window"
    elif history.get("last") and now - datetime.fromisoformat(history["last"]) < timedelta(hours=24):
        decision = "cooldown"
    else:
        decision = "candidate_requested"
        history["last"] = now.isoformat()
        result["train"] = True
    result["decision"] = decision
    history["seen"][batch] = decision
    return result


def git(*args, content=None):
    return subprocess.run(["git", *args], input=content, text=True,
                          stdout=subprocess.PIPE, check=True).stdout.strip()


def shared_decision(rows, mode):
    # A non-fast-forward push fails before any training output is emitted.
    ref = "refs/heads/" + BRANCH
    parent = []
    history = {"seen": {}}
    if git("ls-remote", "--heads", "origin", ref):
        git("fetch", "--no-tags", "origin", ref)
        head = git("rev-parse", "FETCH_HEAD")
        history = json.loads(git("show", head + ":state.json"))
        parent = ["-p", head]
    result = decide(rows, history, mode, datetime.now(UTC))
    if result["decision"] == "duplicate":
        return result
    history["latest"] = result
    blob = git("hash-object", "-w", "--stdin", content=json.dumps(history, sort_keys=True))
    tree = git("mktree", "-z", content=f"100644 blob {blob}\tstate.json\0")
    commit = git("-c", "user.name=github-actions[bot]", "-c",
                 "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit-tree", tree, *parent, "-m", "Record drift decision " + result["batch"] + " run " + os.environ["GITHUB_RUN_ID"])
    git("push", "origin", commit + ":" + ref)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("batch", type=Path)
    parser.add_argument("--actions", action="store_true")
    args = parser.parse_args()
    rows = load(args.batch)
    if not args.actions:
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "state.json"
            state = {"seen": {}}
            first = decide(rows, state, "frozen", datetime.now(UTC))
            file.write_text(json.dumps(state))
            second = decide(rows, json.loads(file.read_text()), "frozen", datetime.now(UTC))
            print(first["decision"], first["qualifying"])
            print("Replay:", second["decision"])
            if first["train"] or second["train"] or second["decision"] != "duplicate":
                raise RuntimeError("Replay test failed")
            print("PASS: local simulation, zero training requests")
        return
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Requires GitHub Actions")
    mode = os.environ.get("DRIFT_MODE") or "disabled"
    if mode not in ("enabled", "frozen", "disabled"):
        raise ValueError("Expected enabled, disabled or frozen")
    if mode == "enabled" and os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        mode = "disabled"
    result = shared_decision(rows, mode)
    report = json.dumps(result, indent=2)
    Path("drift-decision.json").write_text(report)
    print(report)
    if result["flagged"]:
        print("::warning::Drift flagged. See drift-decision.json for affected metrics.")
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("train=" + str(result["train"]).lower(), file=output)


if __name__ == "__main__":
    main()

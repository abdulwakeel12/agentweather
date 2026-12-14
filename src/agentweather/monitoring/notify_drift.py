"""Preview a drift issue, or publish it when explicitly enabled in Actions."""
import argparse
import json
import os
import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

KINDS = {"model_error": "Model error", "input_distribution": "Input distribution"}
DECISIONS = {
    "monitor": "Monitor only",
    "disabled": "Drift training disabled",
    "deferred_compute_frozen": "Training deferred while compute is frozen",
    "cooldown": "Training cooldown active",
    "candidate_requested": "Candidate requested, check the training job for the result",
    "outside_freshness_window": "Outside training freshness window",
    "duplicate": "Previously processed batch",
}


def prepare(decision, kind, url):
    batch = decision["batch"]
    if not re.fullmatch("[a-f0-9]{64}", batch):
        raise ValueError("Invalid batch identifier")
    flagged = decision["flagged"]
    qualifying = decision["qualifying"]
    if not isinstance(flagged, list) or not isinstance(qualifying, list):
        raise ValueError("Invalid metric list")
    if not all(re.fullmatch("[a-zA-Z0-9_]{1,80}", name) for name in flagged + qualifying):
        raise ValueError("Unexpected metric name")
    if not set(qualifying).issubset(flagged):
        raise ValueError("Inconsistent qualifying metrics")
    if not flagged:
        return None
    label = KINDS[kind]
    title = f"[AgentWeather] {label} drift review ({len(flagged)} flagged)"
    marker = f"<!-- agentweather-drift:{kind}:{batch} -->"
    body = "\n\n".join([
        marker,
        f"**Flagged metrics** — {', '.join(flagged)}",
        f"**Qualifying for training review** — {', '.join(qualifying) or 'None'}",
        f"**Decision** — {DECISIONS[decision['decision']]}",
        "Review the scores and thresholds in the drift-events artifact. Check data quality "
        "and recent model errors before considering a candidate for promotion.",
        f"[Open forecast monitoring run]({url})",
    ])
    return {"title": title, "body": body}


def publish(issue, kind, api, now):
    marker = issue["body"].splitlines()[0]
    prefix = f"<!-- agentweather-drift:{kind}:"
    recent = False
    page = 1
    while True:
        entries = api(f"?state=all&per_page=100&page={page}")
        for entry in entries:
            if "pull_request" in entry or entry["user"]["login"] != "github-actions[bot]":
                continue
            body = entry.get("body") or ""
            if marker in body:
                return "Skipped duplicate batch"
            if body.startswith(prefix) and now - datetime.fromisoformat(entry["created_at"]) < timedelta(hours=24):
                recent = True
        if len(entries) < 100:
            break
        page += 1
    if recent:
        return "Skipped during 24-hour notification cooldown"
    result = api("", issue)
    return "Created issue " + result["html_url"]


def github_api(suffix, data=None):
    endpoint = "repos/" + os.environ["GITHUB_REPOSITORY"] + "/issues"
    command = ["gh", "api", endpoint + suffix]
    if data is not None:
        command.extend(["--method", "POST", "--input", "-"])
    response = subprocess.run(command, input=json.dumps(data) if data else None,
                              text=True, stdout=subprocess.PIPE, check=True, timeout=45)
    return json.loads(response.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    decision = json.loads(Path("drift-decision.json").read_text(encoding="utf-8"))
    url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    issue = prepare(decision, args.kind, url)
    status = "No flagged metrics. No issue needed."
    if issue:
        status = "Preview only. No issue sent."
        if args.publish:
            if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("DRIFT_ISSUES") != "enabled":
                raise SystemExit("Publishing requires enabled mode in GitHub Actions")
            status = publish(issue, args.kind, github_api, datetime.now(UTC))
    print(status)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        print("## Drift notification", status, sep="\n\n", file=summary)
        if issue:
            print("", "### " + issue["title"], issue["body"], sep="\n\n", file=summary)


if __name__ == "__main__":
    main()

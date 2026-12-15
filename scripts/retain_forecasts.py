"""Keep verified public forecasts available between publication and evaluation."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

MANIFEST = "deployment/cloud_data/publication.json"
CORE = {"forecast.csv", "baseline_predictions.csv", "execution_log.json"}
REPORT = {"report.md", "report_metadata.json"}


def git(*args):
    return subprocess.check_output(["git", *args])


def collect(history=False):
    current = json.loads(Path(MANIFEST).read_bytes())["run_id"]
    commits = git("log", "--first-parent", "--format=%H", "HEAD", "--", MANIFEST).decode().split() if history else ["HEAD"]
    seen = {current} if history else set()
    for commit in commits:
        raw = git("show", f"{commit}:{MANIFEST}")
        manifest = json.loads(raw)
        rid = manifest["run_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", rid):
            raise ValueError("Invalid publication ID")
        target = Path("deployment/forecast_history") / rid
        if rid in seen or Path("deployment/evaluated_runs", rid, "publication.json").exists():
            continue
        seen.add(rid)
        files = manifest["files"]
        if set(files) not in (CORE, CORE | REPORT):
            print("Skipped unsupported file list", rid)
            continue
        payload = {"publication.json": raw}
        for name, digest in files.items():
            data = git("show", f"{commit}:deployment/cloud_data/experimental_forecasts/{rid}/{name}")
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Checksum mismatch for {rid}/{name}")
            payload[name] = data
        log = json.loads(payload["execution_log.json"])
        if log.get("run_id") != rid or log.get("status") != "success" or log.get("mode") != "experimental_mixed_source":
            continue
        if target.exists():
            if any((target / n).read_bytes() != b for n, b in payload.items()):
                raise ValueError(f"Conflicting archive for {rid}")
            continue
        yield target, payload


def save(items):
    for target, payload in items:
        target.mkdir(parents=True)
        for name, content in payload.items():
            (target / name).write_bytes(content)


if __name__ == "__main__":
    save(collect())

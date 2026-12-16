"""Read-only checks for local evaluation manifests and public GitHub Actions."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com/repos/abdulwakeel12/agentweather/actions/"


def get(path):
    with urlopen(Request(API + path, headers={"User-Agent": "AgentWeather-audit"}), timeout=15) as r:
        return json.load(r)


def local():
    good, bad = set(), []
    for p in (ROOT / "deployment/evaluated_runs").glob("*/evaluations/*/alert_quality.json"):
        folder = p.parents[2]
        try:
            m = json.loads((folder / "publication.json").read_bytes())
            row = json.loads(p.read_bytes())
            for f in (p, folder / "forecast.csv"):
                raw = f.read_bytes()
                expected = m["files"][f.relative_to(folder).as_posix()]
                if expected not in {hashlib.sha256(b).hexdigest() for b in
                                    (raw, raw.replace(b"\r\n", b"\n"))}:
                    raise ValueError("checksum mismatch")
            if (m["run_id"] != folder.name or row["run_id"] != folder.name
                    or row["forecast_sha256"] != m["files"]["forecast.csv"]
                    or len(row["rows"]) != 14):
                raise ValueError("identity or row count")
            good.add(folder.name)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            bad.append((folder.name, str(exc)))
    print("Verified published alert summaries excluding initial 43:", len(good))
    print("Rejected:", len(bad), bad[:3])
    if not good:
        print("No automated summary evidence in this checkout yet.")
    return bad


def cloud():
    for w in get("workflows?per_page=100")["workflows"]:
        print("\n", w["name"], w["state"])
        runs = get(f"workflows/{w['id']}/runs?branch=main&per_page=3")["workflow_runs"]
        for r in runs:
            print(r["created_at"], r["id"], r["event"], r["head_sha"][:7], r["conclusion"] or r["status"])
        if runs:
            for job in get(f"runs/{runs[0]['id']}/jobs?per_page=100")["jobs"]:
                print("  ", job["name"], job["conclusion"] or job["status"])
                for step in job.get("steps", []):
                    if step.get("conclusion") == "failure":
                        print("   Failed:", step["name"])
    print("Workflow status alone cannot confirm remote row contents or promotion.")


if __name__ == "__main__":
    errors = local()
    if "--offline" not in sys.argv:
        try:
            cloud()
        except (URLError, TimeoutError, ValueError, KeyError) as exc:
            sys.exit(f"Cloud verification incomplete: {exc}")
    if errors:
        sys.exit(1)

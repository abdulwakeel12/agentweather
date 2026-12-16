"""Decide when to issue a Karachi bulletin from the previous publication."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKT = timezone(timedelta(hours=5))


def instant(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Missing timezone")
    return stamp.astimezone(PKT)


def decide(now, current, prior, prior_day):
    day = instant(now).date().isoformat()
    new = []
    for item in current:
        if not any(
            old["label"] == item["label"]
            and instant(old["start"]) <= instant(item["end"])
            and instant(item["start"]) <= instant(old["end"])
            and (old["severity"] == "Elevated" or old["severity"] == item["severity"])
            for old in prior
        ):
            new.append(item["label"])
    reasons = ["daily"] if day != prior_day else []
    if new:
        reasons.append("new_or_escalated_alert")
    return dict(day_pkt=day, reasons=reasons, new_conditions=sorted(set(new)))


def schedule(folder, previous, hazards, now):
    day = instant(now).date().isoformat()
    status = previous["status"]
    if status == "verified":
        try:
            folder = Path(folder)
            pub = json.loads((folder / "publication.json").read_bytes())
            rid = previous["run_id"]
            if pub["run_id"] != rid or Path(rid).name != rid or rid in ("", ".."):
                raise ValueError("Publication changed")
            name = "report_metadata.json"
            raw = (folder / "experimental_forecasts" / rid / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != pub["files"][name]:
                raise ValueError("Checksum mismatch")
            meta = json.loads(raw)
            if meta["agent_run_id"] != rid:
                raise ValueError("Run mismatch")
            last = meta.get("bulletin", {}).get("day_pkt") or instant(
                pub["generated_at_utc"]).date().isoformat()
            return decide(now, hazards["windows"], meta["hazards"]["windows"], last)
        except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
            status = "invalid_metadata"
    return dict(day_pkt=day, reasons=["recovery_" + status], new_conditions=[])

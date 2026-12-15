"""Summarise one saved run without inferring missing call outcomes."""
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))
NODES = {"monitor_inputs": "Drift · inputs", "forecast": "Forecast",
         "alert_policy": "Alert", "report": "Weather report"}


def timeline(log):
    events = log.get("agent_events")
    if not isinstance(events, list):
        return []
    rows = []
    for event in events:
        if not isinstance(event, dict):
            continue
        try:
            t = datetime.fromisoformat(str(event.get("timestamp_utc")).replace("Z", "+00:00"))
            stamp = t.astimezone(PKT).strftime("%d %b %H:%M:%S") if t.tzinfo else "Unavailable"
        except (ValueError, OverflowError):
            stamp = "Unavailable"
        node = str(event.get("node") or "Unknown")
        rows.append({"Time (PKT)": stamp, "Agent": NODES.get(node, node),
                     "Status": str(event.get("status") or "Unknown").capitalize(),
                     "Decision": str(event.get("message") or "No message recorded")})
    return rows


def drift_summary(log):
    flags = log.get("flagged_metrics")
    status = log.get("monitoring_status")
    if isinstance(flags, list) and flags:
        return "warning", "Input distribution flags · " + ", ".join(str(m).replace("_", " ") for m in flags)
    if status == "no_screening_flags" and flags == []:
        return "success", "No input distribution flags recorded."
    if status and status != "no_screening_flags":
        return "info", "Saved input check · " + str(status).replace("_", " ")
    return "info", "Input screening results unavailable."


def call_summary(rows):
    calls = [r for r in rows if r["Status"] in ("Succeeded", "Failed")]
    times = [r.get("Latency (ms)") for r in calls]
    valid = [t for t in times if type(t) in (int, float) and 0 <= t < float("inf")]
    return (len(calls), sum(r["Status"] == "Failed" for r in calls),
            f"{sum(valid)/len(valid):.1f} ms" if valid and len(valid) == len(calls) else "—")

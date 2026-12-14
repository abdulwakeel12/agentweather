"""Read-only handoff from the previous published forecast ledger."""
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

from src.agentweather.storage.forecast_ledger import build_ledger


def previous_ledger(folder, origin):
    folder = Path(folder)
    manifest = folder / "publication.json"
    if not manifest.exists():
        return {"status": "first_run"}
    try:
        meta = json.loads(manifest.read_bytes())
        rid = meta["run_id"]
        if not re.fullmatch(r"\d{8}T\d{12}_[a-f0-9]{8}", rid):
            raise ValueError("run ID")
        run = folder / "experimental_forecasts" / rid
        for name in ("forecast.csv", "baseline_predictions.csv", "execution_log.json"):
            if hashlib.sha256((run/name).read_bytes()).hexdigest() != meta["files"][name]:
                raise ValueError("checksum")
        ledger = build_ledger(run)
        cutoff = pd.Timestamp(ledger.origin_utc.iloc[0])
        if cutoff >= origin:
            return {"status": "not_earlier"}
        if origin - cutoff >= pd.Timedelta(hours=24):
            return {"status": "no_overlap"}
        rows = ledger.loc[ledger.method == "selected_models"]
        return {"status": "verified", "run_id": rid, "origin": cutoff.isoformat(),
                "rows": rows[["target_utc", "metric", "forecast_value"]].to_dict("records")}
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
        return {"status": "invalid_publication"}


def compare(previous, frame):
    result = {k: v for k, v in previous.items() if k != "rows"}
    if previous["status"] != "verified":
        return result
    prior = pd.DataFrame(previous["rows"]).pivot(
        index="target_utc", columns="metric", values="forecast_value")
    prior.index = pd.to_datetime(prior.index, utc=True)
    current = frame.set_index(pd.to_datetime(frame.valid_time_utc, utc=True))
    common = prior.index.intersection(current.index)
    if common.empty:
        return {"status": "no_overlap"}
    result["hours"] = len(common)
    for key in ("temperature_c", "us_aqi"):
        delta = current.loc[common, key].astype(float) - prior.loc[common, key]
        result[key] = round(float(delta.abs().mean()), 2)
    return result


def describe(result):
    if result.get("status") != "verified":
        return "Previous forecast comparison unavailable (" + result["status"] + ")."
    return (f"Across {result['hours']} matching hours, forecasts changed by an average "
            f"of {result['temperature_c']:.2f} °C and {result['us_aqi']:.2f} AQI points "
            "in absolute terms. These changes compare predictions, not measured errors.")

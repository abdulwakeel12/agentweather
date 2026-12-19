"""Complete future intervals for the experimental display, separate from model scoring."""
import numpy as np
import pandas as pd

HOUR = pd.Timedelta(hours=1)
VALUES = ["temperature_c", "humidity_pct", "us_aqi", "wind_speed_ms",
          "precipitation_mm", "uv_index"]
METHOD = "same_hour_7d_v1"


def endpoints(origin, issued):
    origin, issued = pd.Timestamp(origin), pd.Timestamp(issued)
    if any(pd.isna(x) or x.tzinfo is None for x in (origin, issued)):
        raise ValueError("Expected timezone-aware timestamps")
    origin, issued = origin.tz_convert("UTC"), issued.tz_convert("UTC")
    if origin != origin.floor("h") or not origin <= issued <= origin + 3 * HOUR:
        raise ValueError("Invalid or stale input cutoff")
    return pd.date_range(issued.ceil("h") + HOUR, periods=24, freq="h")


def build_window(raw, history, origin, issued):
    target = endpoints(origin, issued)
    if (not history.index.is_unique or history.index.tz is None or
            history.index.max() != origin or history.index.hasnans):
        raise ValueError("History must end at cutoff")
    tail = []
    for end in target[target > origin + 24 * HOUR]:
        # Use the seven most recent occurrences of this hour known at cutoff.
        latest = end - pd.Timedelta(days=2)
        times = pd.date_range(end=latest, periods=7, freq="24h")
        samples = history.reindex(times)[VALUES + ["rain_mm", "wind_direction_deg"]].astype(float)
        if times.max() > origin or not np.isfinite(samples.to_numpy()).all():
            raise ValueError("Incomplete same-hour history")
        row = samples[VALUES].mean().to_dict()
        row["rain_probability"] = float((samples.rain_mm >= 0.1).mean())
        angles = np.deg2rad(samples.wind_direction_deg[samples.wind_speed_ms > 0])
        vector = np.exp(1j * angles).mean() if len(angles) else 0j
        valid = bool(abs(vector) > 1e-6)
        row.update(valid_time_utc=end.isoformat(), wind_direction_vector_valid=valid,
                   wind_direction_deg=float(np.angle(vector, deg=True) % 360) if valid else None)
        tail.append(row)
    meta = dict(method=METHOD, start=target[0].isoformat(), end=target[-1].isoformat(),
                tail=tail, origin=pd.Timestamp(origin).isoformat())
    return restore_window(raw, meta, origin, issued), meta


EXTENDED = "direct_ridge_logistic_v1"


def model_window(raw, history, origin, issued):
    """Use direct models on the missing endpoints, retaining the original comparator."""
    fallback, meta = build_window(raw, history, origin, issued)
    if not meta["tail"]:
        return fallback, meta
    expected = pd.date_range(end=origin, periods=len(history), freq="h")
    if not history.index.equals(expected):
        raise ValueError("Extended training requires continuous hourly history")
    for key in ("weather_retrieved_at_utc", "air_retrieved_at_utc"):
        times = pd.to_datetime(history[key], utc=True, format="mixed")
        if times.isna().any() or (times > issued).any():
            raise ValueError("Unavailable inputs at forecast generation")
    from src.agentweather.models.horizon_shadow import predict, night_adjust
    rows = []
    try:
        for base in meta["tail"]:
            end = pd.Timestamp(base["valid_time_utc"])
            lead = int((end - origin) / HOUR)
            pred, count, wet = predict(history, lead)
            uv = pred["uv_index"]
            if not np.isfinite(uv):
                raise ValueError("Invalid UV")
            pred["uv_index"] = night_adjust(uv, end)
            valid = bool(np.isfinite(pred["wind_direction_deg"]) and pred["wind_speed_ms"] > 0)
            if not valid:
                pred["wind_direction_deg"] = None
            rows.append(dict(pred, valid_time_utc=end.isoformat(), training_rows=count,
                             wet_examples=wet, lead=lead, raw_uv=uv,
                             wind_direction_vector_valid=valid))
        extended = dict(meta, method=EXTENDED, seven_day_tail=meta["tail"], tail=rows)
        return restore_window(raw, extended, origin, issued), extended
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        print("Extended forecast fallback:", error, flush=True)
        meta["fallback_reason"] = str(error)
        return fallback, meta


def restore_window(raw, meta, origin, issued):
    target = endpoints(origin, issued)
    origin = pd.Timestamp(origin)
    if (meta["method"] not in (METHOD, EXTENDED) or pd.Timestamp(meta["origin"]) != origin or
            meta["start"] != target[0].isoformat() or meta["end"] != target[-1].isoformat()):
        raise ValueError("Window no longer matches issue time or cutoff")
    cols = ["valid_time_utc", *VALUES, "rain_probability",
            "wind_direction_deg", "wind_direction_vector_valid"]
    core = raw[cols].copy()
    core["valid_time_utc"] = pd.to_datetime(core.valid_time_utc, utc=True)
    if len(core) != 24 or not (pd.DatetimeIndex(core.valid_time_utc) == (
            pd.date_range(origin + HOUR, periods=24, freq="h").tz_convert("UTC"))).all():
        raise ValueError("Unexpected raw forecast times")
    core = core.loc[core.valid_time_utc >= target[0]].copy()
    core["source"] = "Selected models"
    if len(core) + len(meta["tail"]) != 24:
        raise ValueError("Incomplete forecast window")
    if meta["tail"]:
        tail = pd.DataFrame(meta["tail"])[cols].copy()
        tail["valid_time_utc"] = pd.to_datetime(tail.valid_time_utc, utc=True)
        tail["source"] = ("Extended models" if meta["method"] == EXTENDED
                          else "7-day same-hour estimate")
        core = pd.concat([core, tail], ignore_index=True)
    if not (pd.DatetimeIndex(core.valid_time_utc) == (target)).all():
        raise ValueError("Forecast endpoints are not consecutive")
    if (not np.isfinite(core[VALUES + ["rain_probability"]].to_numpy(float)).all()
            or not core.rain_probability.between(0, 1).all()
            or not core.humidity_pct.between(0, 100).all()
            or core[VALUES[2:]].lt(0).any().any()):
        raise ValueError("Invalid forecast values")
    valid = core.wind_direction_vector_valid.astype(str).str.lower().isin(["true", "1"])
    if not pd.to_numeric(core.loc[valid, "wind_direction_deg"]).between(0, 360).all():
        raise ValueError("Invalid bearing")
    return core.reset_index(drop=True)


def label(meta):
    count = len(meta["tail"])
    if not count:
        return "All 24 intervals use selected models."
    if meta.get("method") == EXTENDED:
        evidence = ("Forecast leads 25 and 26 were backtested separately on one dry week "
                    "and one wet week. Live accuracy remains unverified.")
        if count > 2:
            evidence += " The backtest did not cover later leads."
        return (f"First {24-count} hours use selected models. Final {count} hours use experimental "
                "Ridge and logistic regression forecasts. All 24 hours are screened. "
                f"{evidence} Original model scores exclude the extended hours.")
    return (f"First {24-count} intervals use selected models. Final {count} use experimental "
            "seven-day same-hour estimates, including historical rain frequency. "
            "These fallback estimates have no verified live accuracy and are excluded from model scores and hazard checks.")

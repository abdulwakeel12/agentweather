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


def restore_window(raw, meta, origin, issued):
    target = endpoints(origin, issued)
    origin = pd.Timestamp(origin)
    if (meta["method"] != METHOD or pd.Timestamp(meta["origin"]) != origin or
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
        tail["source"] = "7-day same-hour estimate"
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
    return (f"First {24-count} intervals use selected models. Final {count} use experimental "
            "seven-day same-hour estimates, including historical rain frequency. "
            "These extra estimates are unvalidated and excluded from model scores and hazard checks.")

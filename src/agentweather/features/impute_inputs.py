"""Short-gap estimates for derived hourly inputs, never for training labels."""
import numpy as np
import pandas as pd

MAX_HOURS = 2
ELIGIBLE = ("temperature_c", "humidity_pct", "wind_speed_ms", "us_aqi",
            "pm2_5_ug_m3", "pm10_ug_m3")


def fill_inputs(frame):
    """Return a copy and donor ages. Zero denotes no replacement."""
    index = frame.index
    if (not isinstance(index, pd.DatetimeIndex) or index.tz is None or index.hasnans
            or not index.is_unique or not index.is_monotonic_increasing
            or not index.equals(index.floor("h"))):
        raise ValueError("Expected ordered unique timezone-aware hours")
    result = frame.copy()
    ages = pd.DataFrame(index=index)
    times = index.to_series()
    for name in ELIGIBLE:
        if name not in frame:
            continue
        values = pd.to_numeric(frame[name], errors="raise")
        if np.isinf(values.to_numpy(dtype=float, na_value=np.nan)).any():
            raise ValueError(f"Infinite value in {name}")
        # Derive age from original donors only, even when several rows are missing.
        donor = times.where(values.notna()).ffill()
        age = (times - donor) / pd.Timedelta(hours=1)
        replace = values.isna() & age.between(1, MAX_HOURS)
        result[name] = values.where(~replace, values.ffill())
        ages[name] = age.where(replace, 0).astype(int)
    return result, ages


def summarize(ages):
    return {
        "method": "previous_available_hour",
        "maximum_age_hours": MAX_HOURS,
        "filled_cells": int((ages > 0).sum().sum()),
        "affected_hours": int((ages > 0).any(axis=1).sum()),
        "by_metric": {name: int((ages[name] > 0).sum()) for name in ages},
    }

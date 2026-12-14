"""Experimental Karachi SARIMAX adjustment against ERA5. No live integration.

Fixed mean signed errors from 55 Nov/Dec 2026 reference hours ending
2026-12-01 00:00 UTC, averaging duplicate targets before computing each bin.
This is a seasonal candidate, not a station-based calibration.
"""
from datetime import datetime, timedelta, timezone
from math import isfinite

PKT = timezone(timedelta(hours=5))
OFFSETS_C = (3.4844296294244543, 1.1574957463516706,
             -0.3649277719986776, 1.852012338951583)


def adjust_temperature(temperature_c, valid_time, *, model):
    """Return a new candidate value for a single hourly prediction."""
    if model != "sarimax":
        raise ValueError("Expected SARIMAX model")
    if not isinstance(valid_time, datetime) or valid_time.utcoffset() is None:
        raise ValueError("Timezone-aware target required")
    local = valid_time.astimezone(PKT)
    if local.minute or local.second or local.microsecond:
        raise ValueError("Expected exact hourly target")
    value = float(temperature_c)
    if not isfinite(value):
        raise ValueError("Invalid temperature")
    return value - OFFSETS_C[local.hour // 6]

def adjust_morning(temperature_c, valid_time, *, model):
    """Candidate only. Keep raw SARIMAX from noon to midnight in Karachi."""
    adjusted = adjust_temperature(temperature_c, valid_time, model=model)
    return adjusted if valid_time.astimezone(PKT).hour < 12 else float(temperature_c)

"""Meteorological wind-from bearings for saved forecasts."""
import math
from collections import Counter

POINTS = "N NE E SE S SW W NW".split()


def bearing(row):
    try:
        speed = float(row.get("wind_speed_ms"))
        if not math.isfinite(speed) or speed < 0:
            return "Unavailable"
        if speed == 0:
            return "Calm"
        if str(row.get("wind_direction_vector_valid", True)).lower() not in ("true", "1"):
            return "Unavailable"
        angle = float(row.get("wind_direction_deg"))
        if not 0 <= angle <= 360:
            return "Unavailable"
        point = POINTS[int((angle + 22.5) / 45) % 8]
        return f"{point} {round(angle, 1) % 360:.1f}°"
    except (TypeError, ValueError, OverflowError):
        return "Unavailable"


def wind_summary(frame):
    counts = Counter(bearing(row).split()[0] for row in frame.to_dict("records"))
    calm = counts.pop("Calm", 0)
    missing = counts.pop("Unavailable", 0)
    peak = max(counts.values(), default=0)
    leaders = [p for p in POINTS if counts[p] == peak and peak]
    if not leaders:
        text = "Wind direction was unavailable for all hours."
    elif len(leaders) == 1:
        text = f"Wind is forecast most often from {leaders[0]} ({peak} of {sum(counts.values())} hours with a bearing)."
    else:
        text = f"Wind directions tied for most frequent are {', '.join(leaders)} ({peak} h each)."
    if calm or missing:
        text += f" Calm hours: {calm}. Other hours without a bearing: {missing}."
    return text

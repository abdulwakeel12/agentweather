"""Karachi experimental screening v1. No dispatch or operational warnings."""
import math

import pandas as pd

AUDIENCES = ("General public", "Sensitive groups", "Outdoor workers")
# Project review levels, not official local warning thresholds.
# AQI and UV bands follow https://www.airnow.gov/aqi/aqi-basics/
# and https://www.epa.gov/sunsafety/uv-index-scale-0 respectively.
# Amount is the predicted hourly accumulation. Wind is speed, not gusts.
RULES = (
    ("us_aqi", "Elevated air pollution", "AQI", 101, 151, (
        "Check local air quality before strenuous outdoor activity.",
        "Review exposure plans against local air quality guidance.",
        "Check the worksite air quality plan before heavy outdoor tasks.")),
    ("temperature_c", "Heat", "°C", 35, 40, (
        "Plan outdoor activities for cooler hours.",
        "Arrange access to a cooler space and check-ins.",
        "Review the site's heat plan and shaded break schedule.")),
    ("temperature_c", "Cold", "°C", 10, 5, (
        "Plan warm layers for time outdoors.",
        "Check access to warm indoor spaces.",
        "Review cold-weather clothing and warm break areas.")),
    ("humidity_pct", "High humidity", "%", 85, 95, (
        "Check the temperature alongside humidity when planning outings.",
        "Check indoor cooling options during warm, humid hours.",
        "Review heat-stress conditions at the worksite.")),
    ("precipitation_mm", "Heavy rain potential", "mm/h", 5, 15, (
        "Check local road conditions and avoid flooded routes.",
        "Arrange accessible travel options away from flood-prone roads.",
        "Review site drainage and access routes before outdoor tasks.")),
    ("uv_index", "High UV", "UV index", 6, 8, (
        "Plan shade and protective clothing.",
        "Plan extra shade for people sensitive to sunlight.",
        "Arrange shaded breaks and review sun protection.")),
    ("wind_speed_ms", "Strong wind potential", "m/s", 10, 15, (
        "Check local wind advisories before outdoor plans.",
        "Consider sheltered routes for people with limited mobility.",
        "Check site wind limits before elevated work.")),
)


def evaluate_hazards(frame):
    times = [pd.Timestamp(value) for value in frame["valid_time_utc"]]
    if len(times) != 24 or any(pd.isna(t) or t.tzinfo is None for t in times):
        raise ValueError("Expected 24 timezone-aware forecast hours")
    if any(b - a != pd.Timedelta(hours=1) for a, b in zip(times, times[1:])):
        raise ValueError("Expected consecutive forecast hours")
    if "source" in frame and "7-day same-hour estimate" in frame["source"].values:
        # Additional display estimates have no validated hazard thresholds.
        mask = frame["source"].eq("Selected models")
        times = [t for t, keep in zip(times, mask) if keep]
        frame = frame.loc[mask]
    windows = []
    checks = []
    for metric, label, unit, first, second, advice in RULES:
        cold = second < first
        levels = f"≤ {first} / ≤ {second}" if cold else f"≥ {first} / ≥ {second}"
        checks.append({"Condition": label, "Review / Elevated": f"{levels} {unit}"})
        active = None
        for when, value in zip(times, frame[metric]):
            value = float(value)
            if not math.isfinite(value) or (metric != "temperature_c" and value < 0):
                raise ValueError(f"Invalid {metric}")
            if metric == "humidity_pct" and value > 100:
                raise ValueError("Invalid humidity")
            if (value > first if cold else value < first):
                active = None
                continue
            stamp = when.tz_convert("UTC").isoformat()
            if active is None:
                active = dict(metric=metric, label=label, unit=unit, start=stamp,
                              end=stamp, hours=0, peak=value, severity="Review",
                              messages=dict(zip(AUDIENCES, advice)))
                windows.append(active)
            active["end"] = stamp
            active["hours"] += 1
            active["peak"] = (min if cold else max)(active["peak"], value)
            if (value <= second if cold else value >= second):
                active["severity"] = "Elevated"
    windows.sort(key=lambda item: item["start"])
    return {"version": 1, "checks": checks, "windows": windows}


def window_summary(item):
    start, end = [pd.Timestamp(item[key]).tz_convert("Asia/Karachi") for key in ("start", "end")]
    period = start.strftime("%d %b %H:%M")
    if item["hours"] > 1:
        period += end.strftime(" to %d %b %H:%M")
    return (f"{item['label']} ({item['severity']}) at {period} PKT "
            f"— {item['peak']:.2f} {item['unit']} at the most extreme hour.")

"""Read only the selected forecast's saved flags. All timestamps are interval ends."""
import math
import pandas as pd

GROUPS = ("General public", "Sensitive groups", "Outdoor workers")


def readable_window(item, allowed):
    start, end = (pd.Timestamp(item[k]).tz_convert("UTC") for k in ("start", "end"))
    hours = item["hours"]
    if type(hours) is not int or not 1 <= hours <= 24:
        raise ValueError("Invalid flag duration.")
    times = pd.date_range(start, periods=hours, freq="h")
    if end != times[-1] or not times.isin(allowed).all():
        raise ValueError("Flag outside screened hours.")
    if item["severity"] not in ("Review", "Elevated") or not math.isfinite(item["peak"]):
        raise ValueError("Invalid alert severity or value.")
    if not all(isinstance(item["messages"].get(g), str) and item["messages"][g].strip()
               for g in GROUPS):
        raise ValueError("Missing audience guidance.")
    def local(t):
        return t.tz_convert("Asia/Karachi").strftime("%d %b %H:%M")
    return local(start-pd.Timedelta(hours=1)) + " – " + local(end) + " PKT"


def briefing(frame):
    high = frame.iloc[frame.temperature_c.argmax()]
    when = high["Time (PKT)"].strftime("%d %b at %H:%M")
    return [
        f"Karachi could reach {high.temperature_c:.1f} °C on {when} PKT, "
        f"with a low of {frame.temperature_c.min():.1f} °C over the forecast period. "
        f"Humidity is forecast to range from {frame.humidity_pct.min():.0f}% to {frame.humidity_pct.max():.0f}%.",
        f"Modelled US AQI ranges from {frame.us_aqi.min():.1f} to {frame.us_aqi.max():.1f}. "
        f"The UV index peaks at {frame.uv_index.max():.2f}, "
        f"and winds could reach {frame.wind_speed_ms.max():.1f} m/s.",
        f"Total forecast precipitation is {frame.precipitation_mm.sum():.2f} mm. "
        f"The highest chance of rain in any single hour is {100*frame.rain_probability.max():.1f}%."
    ]

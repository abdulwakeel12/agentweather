"""Presentation helpers for saved Karachi forecasts."""
import pandas as pd


def coverage(frame, now):
    times = frame["valid_time_utc"]
    hour = pd.Timedelta(hours=1)
    if len(times) != 24 or not times.diff().iloc[1:].eq(hour).all():
        raise ValueError("Expected 24 consecutive hourly endpoints.")
    extra = 0
    if "source" in frame:
        extra = int(frame.source.eq("7-day same-hour estimate").sum())
        extended = int(frame.source.eq("Extended models").sum())
        expected = (["Selected models"]*(24-extra-extended) + ["Extended models"]*extended
                    + ["7-day same-hour estimate"]*extra)
        if extended > 3 or (extended and extra) or frame.source.tolist() != expected:
            raise ValueError("Unexpected forecast sources.")
    return times.iloc[0]-hour, times.iloc[-1], int(((times-hour) >= now).sum()), extra


def rain_label(probability):
    percent = probability * 100
    if 0 < percent < 1:
        return "<1%"
    if 99 < percent < 100:
        return ">99%"
    return f"{percent:.0f}%"


def hourly_table(frame, wind):
    return pd.DataFrame({
        "Hour ending (PKT)": frame["Time (PKT)"].dt.strftime("%d %b %H:%M"),
        "Source": frame["source"] if "source" in frame else "Selected models",
        "°C": frame.temperature_c.round(1),
        "US AQI": frame.us_aqi.round(1),
        "Rain chance (%)": (100*frame.rain_probability).round(3),
        "Precip. (mm)": frame.precipitation_mm.round(4),
        "Humidity (%)": frame.humidity_pct.round(1),
        "UV": frame.uv_index.round(2),
        "Wind (m/s)": frame.wind_speed_ms.round(2),
        "Wind from": wind,
    })

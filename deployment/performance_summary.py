"""Read-only comparisons using saved evaluation results."""
import math
import pandas as pd

LABELS = {"us_aqi": "US AQI", "uv_index": "UV index", "temperature_c": "Temperature (°C)",
          "humidity_pct": "Humidity (pp)", "precipitation_mm": "Precipitation (mm)",
          "wind_speed_ms": "Wind speed (m/s)", "wind_direction_deg": "Wind direction (°)",
          "rain_probability": "Rain probability"}


def review_table(records):
    rows = []
    seen = set()
    for item in records:
        key = item["Output"]
        if key in seen:
            raise ValueError("Duplicate review output")
        seen.add(key)
        error, ref = item.get("Error"), item.get("Reference")
        status = item.get("Status")
        if status not in ("Flagged for review", "Within reference", "Within validation reference"):
            status = "Insufficient data"
        if any(v is None for v in (error, ref)):
            status = "Insufficient data"
        for value in (error, ref):
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError("Invalid review score")
        delta = None
        if status != "Insufficient data" and ref > 0:
            delta = 100 * (error / ref - 1)
        rows.append({"Output": LABELS.get(key, key), "Measure": item["Measure"],
                     "Error": error, "Reference": ref, "Difference (%)": delta, "Status": status})
    return pd.DataFrame(rows)


def history(scores, metric, lead=None):
    selected = scores.loc[scores.metric == metric].copy()
    keys = ["rmse", "mae", "r2"]
    if "previous_day" not in set(selected.model) or selected.model.isna().any():
        raise ValueError("Missing previous-day comparison.")
    for model, group in selected.groupby("model"):
        if sorted(group.horizon_hours) != list(range(1, 25)):
            raise ValueError("Expected each lead 1–24 once for " + model)
    for k in keys:
        selected[k] = pd.to_numeric(selected[k], errors="raise")
        if not selected[k].map(math.isfinite).all() or (k != "r2" and (selected[k] < 0).any()):
            raise ValueError("Invalid historical score.")
    if lead is not None:
        if lead not in range(1, 25):
            raise ValueError("Unknown forecast horizon.")
        selected = selected[selected.horizon_hours == lead]
    return selected.groupby("model", as_index=False)[keys].mean()

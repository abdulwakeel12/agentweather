"""Transient Karachi station context. Never persist the AQICN payload."""
import math
from datetime import UTC, datetime, timedelta

import requests


def number(value):
    if isinstance(value, bool):
        raise ValueError
    result = float(value)
    if not math.isfinite(result):
        raise ValueError
    return result


def reference(cams, token, now=None):
    def fallback(reason):
        try:
            value = number(cams)
            if value < 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            return "unavailable", None, reason
        return "Open-Meteo / CAMS Global estimate", value, reason

    if not token.strip():
        return fallback("missing token")
    try:
        response = requests.get("https://api.waqi.info/feed/@11790/",
                                params={"token": token.strip()}, timeout=10,
                                allow_redirects=False)
        if response.status_code != 200:
            return fallback("HTTP failure")
        payload = response.json()
        if payload["status"] != "ok":
            return fallback("API error")
        data = payload["data"]
        lat, lon = map(number, data["city"]["geo"])
        if str(data["idx"]) != "11790" or abs(lat-24.86) > .35 or abs(lon-67.0) > .35:
            return fallback("station mismatch")
        time = data["time"]
        stamp = datetime.fromisoformat(time.get("iso") or time["s"] + time["tz"])
        if stamp.tzinfo is None:
            return fallback("missing timezone")
        age = (now or datetime.now(UTC)) - stamp.astimezone(UTC)
        if age < timedelta(0):
            return fallback("future timestamp")
        if age > timedelta(hours=2):
            return fallback("stale station")
        value = number(data["aqi"])
        if value < 0:
            return fallback("invalid AQI")
        names = [a["name"].strip() for a in data["attributions"] if a.get("name")]
        if not any(names):
            return fallback("missing attribution")
        return "World Air Quality Index Project / " + ", ".join(names), value, "fresh"
    except requests.exceptions.RequestException:
        return fallback("request failed")
    except (KeyError, AttributeError, TypeError, ValueError, OverflowError):
        return fallback("invalid response")

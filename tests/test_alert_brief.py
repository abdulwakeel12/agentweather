import unittest
import pandas as pd
from deployment.alert_brief import GROUPS, readable_window, briefing


class AlertBriefTests(unittest.TestCase):
    def setUp(self):
        self.times = pd.date_range("2026-12-15 18:00", periods=10, freq="h", tz="UTC")
        self.item = dict(start=self.times[0], end=self.times[-1], hours=10,
                         peak=109.16, severity="Review", messages=dict.fromkeys(GROUPS, "test"))

    def test_cross_midnight(self):
        self.assertEqual(readable_window(self.item, self.times), "15 Dec 22:00 – 16 Dec 08:00 PKT")

    def test_single_hour(self):
        item = dict(self.item, end=self.times[0], hours=1)
        self.assertEqual(readable_window(item, self.times), "15 Dec 22:00 – 15 Dec 23:00 PKT")

    def test_outside(self):
        with self.assertRaises(ValueError):
            readable_window(self.item, self.times[:-1])

    def test_duration(self):
        with self.assertRaises(ValueError):
            readable_window(dict(self.item, hours=9), self.times)

    def test_missing_group(self):
        with self.assertRaises(ValueError):
            readable_window(dict(self.item, messages={}), self.times)

    def test_brief(self):
        frame = pd.DataFrame({"Time (PKT)": self.times.tz_convert("Asia/Karachi"),
                              "rain_probability": .12, "temperature_c": 29., "humidity_pct": 80.,
                              "us_aqi": 90., "uv_index": 2., "wind_speed_ms": 5., "precipitation_mm": .01})
        text = " ".join(briefing(frame))
        self.assertIn("12.0%", text)
        self.assertIn("0.10 mm", text)

import unittest
import pandas as pd
from deployment.weather_summary import coverage, hourly_table, rain_label


class OverviewTests(unittest.TestCase):
    def setUp(self):
        t = pd.date_range("2026-12-15 15:00", periods=24, freq="h", tz="UTC")
        self.f = pd.DataFrame({"valid_time_utc": t, "Time (PKT)": t.tz_convert("Asia/Karachi")})
        self.now = t[0] - pd.Timedelta(hours=1)

    def test_bounds(self):
        start, end, left, extra = coverage(self.f, self.now)
        self.assertEqual((end-start, left, extra), (pd.Timedelta(days=1), 24, 0))

    def test_started(self):
        self.assertEqual(coverage(self.f, self.now + pd.Timedelta(seconds=1))[2], 23)

    def test_estimates(self):
        self.f["source"] = ["Selected models"]*22 + ["7-day same-hour estimate"]*2
        self.assertEqual(coverage(self.f, self.now)[3], 2)
        self.f.loc[0, "source"] = "unknown"
        with self.assertRaises(ValueError):
            coverage(self.f, self.now)

    def test_gap(self):
        with self.assertRaises(ValueError):
            coverage(self.f.drop(2), self.now)

    def test_rain(self):
        self.assertEqual([rain_label(x) for x in (0, .003, .45, .999, 1)],
                         ["0%", "<1%", "45%", ">99%", "100%"])

    def test_export(self):
        for name in "temperature_c us_aqi rain_probability precipitation_mm humidity_pct uv_index wind_speed_ms".split():
            self.f[name] = .25
        result = hourly_table(self.f, ["Calm"] * 24)
        self.assertEqual(result.iloc[0]["Rain chance (%)"], 25)
        self.assertEqual(result.iloc[0]["Hour ending (PKT)"], "15 Dec 20:00")
        self.assertEqual(self.f.rain_probability.max(), .25)

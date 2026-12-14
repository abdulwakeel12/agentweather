"""Offline checks for experimental forecast screening."""
import unittest

import pandas as pd

from src.agentweather.agents.hazard_rules import AUDIENCES, RULES, evaluate_hazards, window_summary


class HazardChecks(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({
            "valid_time_utc": pd.date_range("2026-12-01 18:00", periods=24, freq="h", tz="UTC"),
            "temperature_c": 24, "humidity_pct": 60, "us_aqi": 65, "uv_index": 3,
            "precipitation_mm": 0, "wind_speed_ms": 2, "rain_probability": 1.0,
        })

    def test_quiet(self):
        self.assertEqual(evaluate_hazards(self.frame)["windows"], [])

    def test_boundaries(self):
        self.assertEqual(len({rule[0] for rule in RULES}), 6)
        for metric, label, unit, first, second, _ in RULES:
            with self.subTest(label=label):
                frame = self.frame.copy()
                frame.loc[0, metric] = first
                frame.loc[2, metric] = second
                windows = evaluate_hazards(frame)["windows"]
                self.assertEqual([w["severity"] for w in windows], ["Review", "Elevated"])
                self.assertEqual(windows[0]["label"], label)
                self.assertEqual(windows[1]["unit"], unit)
                self.assertEqual(tuple(windows[0]["messages"]), AUDIENCES)
                self.assertEqual(len(set(windows[0]["messages"].values())), 3)

    def test_cold_window_and_midnight(self):
        self.frame.loc[:2, "temperature_c"] = [9, 3, 7]
        window, = evaluate_hazards(self.frame)["windows"]
        self.assertEqual((window["peak"], window["severity"], window["hours"]), (3, "Elevated", 3))
        self.assertIn("01 Dec 23:00 to 02 Dec 01:00 PKT", window_summary(window))

    def test_simultaneous(self):
        self.frame.loc[23, ["us_aqi", "temperature_c", "humidity_pct", "precipitation_mm",
                            "uv_index", "wind_speed_ms"]] = [152, 40, 95, 15, 8, 16]
        windows = evaluate_hazards(self.frame)["windows"]
        self.assertEqual(len(windows), 6)
        self.assertTrue(all(w["hours"] == 1 and w["severity"] == "Elevated" for w in windows))

    def test_invalid(self):
        for metric, value in (("humidity_pct", 101), ("wind_speed_ms", -1),
                              ("temperature_c", float("nan")),
                              ("valid_time_utc", self.frame.loc[1, "valid_time_utc"])):
            frame = self.frame.copy()
            frame.loc[0, metric] = value
            with self.assertRaises(ValueError):
                evaluate_hazards(frame)


if __name__ == "__main__":
    unittest.main()

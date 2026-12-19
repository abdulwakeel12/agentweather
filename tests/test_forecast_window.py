import json
import unittest

import pandas as pd

from deployment.forecast_window import HOUR, VALUES, build_window, endpoints, restore_window
from src.agentweather.agents.hazard_rules import evaluate_hazards


class WindowLabelTests(unittest.TestCase):
    def test_direct_label(self):
        from deployment.forecast_window import EXTENDED, label
        text = label({"method": EXTENDED, "tail": pd.DataFrame({"lead": [25, 26]})})
        for phrase in ("First 22", "25 and 26", "backtested separately", "Live accuracy remains unverified",
                       "All 24 hours are screened", "scores exclude"):
            self.assertIn(phrase, text)

    def test_later_lead(self):
        from deployment.forecast_window import EXTENDED, label
        self.assertIn("did not cover later leads", label({"method": EXTENDED, "tail": [25, 26, 27]}))

    def test_fallback_and_original(self):
        from deployment.forecast_window import METHOD, label
        text = label({"method": METHOD, "tail": [{}]})
        self.assertNotIn("backtested", text)
        self.assertIn("excluded from model scores and hazard checks", text)
        self.assertEqual(label({"tail": []}), "All 24 intervals use selected models.")


class ForecastWindowTests(unittest.TestCase):
    def setUp(self):
        self.origin = pd.Timestamp("2026-12-14 18:00Z")
        self.issue = self.origin + pd.Timedelta(minutes=87)
        self.history = pd.DataFrame(1., index=pd.date_range(
            end=self.origin, periods=169, freq="h"), columns=VALUES + ["rain_mm", "wind_direction_deg"])
        self.raw = pd.DataFrame(1., index=range(24), columns=VALUES)
        self.raw["valid_time_utc"] = pd.date_range(self.origin + HOUR, periods=24, freq="h")
        self.raw["wind_direction_vector_valid"] = True
        self.raw["wind_direction_deg"] = 45.
        self.raw["rain_probability"] = 0.1
        self.raw["temperature_c"] = 23.

    def build(self):
        return build_window(self.raw, self.history, self.origin, self.issue)

    def test_window(self):
        original = self.raw.copy()
        frame, meta = self.build()
        self.assertEqual(len(meta["tail"]), 2)
        self.assertEqual(len(frame), 24)
        self.assertEqual(frame.valid_time_utc.iloc[0], self.origin + 3 * HOUR)
        self.assertTrue((frame.valid_time_utc - HOUR >= self.issue).all())
        self.assertEqual(frame.valid_time_utc.iloc[-1], self.origin + 26 * HOUR)
        pd.testing.assert_frame_equal(original, self.raw)
        saved = json.loads(json.dumps(meta, allow_nan=False))
        pd.testing.assert_frame_equal(frame, restore_window(self.raw, saved, self.origin, self.issue))

    def test_boundaries(self):
        for minutes, extra in [(0, 0), (60, 1), (61, 2), (121, 3), (180, 3)]:
            self.issue = self.origin + pd.Timedelta(minutes=minutes)
            self.assertEqual(len(self.build()[1]["tail"]), extra)
        for minutes in [-1, 181]:
            with self.assertRaises(ValueError):
                endpoints(self.origin, self.origin + pd.Timedelta(minutes=minutes))

    def test_history(self):
        idx = self.history.index[1::24]
        self.history.loc[idx, "rain_mm"] = [0, 0, 0, 0, 0, 0.1, 1]
        self.history.loc[idx, "wind_direction_deg"] = [350, 10, 350, 10, 350, 10, 0]
        row = self.build()[0].iloc[-2]
        self.assertAlmostEqual(row.rain_probability, 2/7)
        self.assertLess(min(row.wind_direction_deg, 360-row.wind_direction_deg), 0.01)
        self.history.loc[self.origin + HOUR] = 1.
        with self.assertRaises(ValueError):
            self.build()
        self.history = self.history.iloc[2:-1]
        with self.assertRaises(ValueError):
            self.build()

    def test_hazards(self):
        self.raw.loc[:1, "us_aqi"] = 500
        self.history["us_aqi"] = 500
        self.assertFalse(any(w["metric"] == "us_aqi" for w in
                             evaluate_hazards(self.build()[0])["windows"]))

    def test_rollover_and_invalid_times(self):
        _, meta = self.build()
        with self.assertRaises(ValueError):
            restore_window(self.raw, meta, self.origin, self.issue + HOUR)
        meta["tail"].reverse()
        with self.assertRaises(ValueError):
            restore_window(self.raw, meta, self.origin, self.issue)
        self.raw.loc[0, "valid_time_utc"] = self.origin
        with self.assertRaises(ValueError):
            self.build()

    def test_agent_report(self):
        import importlib.util
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        if not importlib.util.find_spec("langgraph"):
            self.skipTest("requires langgraph")
        from src.agentweather.agents import experimental_agents as agents
        self.raw["prediction_time_utc"] = self.origin
        self.raw["horizon_hours"] = range(1, 25)
        drift = dict(quality_passed=True, flagged_metrics=[], limitations=[], status="passed")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, {"AGENTWEATHER_GROQ_ENABLED": "false"}
        ), patch.object(agents, "assess_drift", return_value=drift), patch.object(
            agents, "datetime"
        ) as clock:
            clock.now.return_value = self.issue.to_pydatetime()
            folder = Path(tmp)
            raw, _, events = agents.run_agents(
                self.history, self.origin, lambda: self.raw, folder, "test",
                publication_dir=folder, future_window=True)
            self.assertEqual(len(events), 4)
            pd.testing.assert_frame_equal(raw, self.raw)
            meta = json.loads((folder / "report_metadata.json").read_bytes())
            self.assertEqual(len(meta["future_window"]["tail"]), 2)
            self.assertIn("Final 2", (folder / "report.md").read_text(encoding="utf-8"))

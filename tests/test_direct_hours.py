import json
import unittest
from unittest.mock import patch

import pandas as pd

from deployment.forecast_window import HOUR, VALUES, model_window, restore_window
from deployment.weather_summary import coverage
from src.agentweather.agents.hazard_rules import evaluate_hazards


class DirectHours(unittest.TestCase):
    def setUp(self):
        self.origin = pd.Timestamp("2026-12-14 18:00Z")
        index = pd.date_range(end=self.origin, periods=1350, freq="h")
        self.history = pd.DataFrame(1., index=index, columns=VALUES + ["rain_mm", "wind_direction_deg"])
        self.history["rain_mm"] = (index.hour == 10).astype(float)
        for key in ("weather_retrieved_at_utc", "air_retrieved_at_utc"):
            self.history[key] = index
        self.raw = pd.DataFrame(1., index=range(24), columns=VALUES)
        self.raw["valid_time_utc"] = pd.date_range(self.origin + HOUR, periods=24, freq="h")
        self.raw["wind_direction_vector_valid"] = True
        self.raw["wind_direction_deg"] = 25.
        self.raw["rain_probability"] = .1

    def test_hours(self):
        for n in range(4):
            issued = self.origin + n * HOUR
            frame, meta = model_window(self.raw, self.history, self.origin, issued)
            self.assertEqual(len(frame), 24)
            self.assertEqual(coverage(frame, issued), (issued, issued + 24*HOUR, 24, 0))
            self.assertEqual(frame.source.tolist(), ["Selected models"]*(24-n) + ["Extended models"]*n)
            self.assertEqual([r["lead"] for r in meta["tail"]], list(range(25, 25+n)))
            recovered = restore_window(self.raw, json.loads(json.dumps(meta, allow_nan=False)),
                                       self.origin, issued)
            pd.testing.assert_frame_equal(frame, recovered)
            frame.loc[23, "us_aqi"] = 180
            self.assertTrue(any(w["metric"] == "us_aqi" and w["end"] == meta["end"]
                                for w in evaluate_hazards(frame)["windows"]))

    def test_late_data(self):
        self.history["air_retrieved_at_utc"] = self.origin + 4*HOUR
        with self.assertRaises(ValueError):
            model_window(self.raw, self.history, self.origin, self.origin + HOUR)

    def test_failed_model_is_explicit(self):
        with patch("src.agentweather.models.horizon_shadow.predict", side_effect=ValueError("no fit")):
            frame, meta = model_window(self.raw, self.history, self.origin, self.origin + HOUR)
        self.assertEqual(meta["fallback_reason"], "no fit")
        self.assertEqual(coverage(frame, self.origin)[-1], 1)
        frame.loc[23, "us_aqi"] = 180
        self.assertFalse(any(w["metric"] == "us_aqi" for w in evaluate_hazards(frame)["windows"]))

import unittest
from evaluate_horizon_shadow import loss


class HorizonScores(unittest.TestCase):
    def test_wrap(self):
        k = "wind_direction_deg"
        self.assertEqual(loss(k, 359, 6, {k: 1, "wind_speed_ms": 1})["candidate_sq"], 4)

    def test_calm(self):
        self.assertIsNone(loss("wind_direction_deg", 2, 3, {"wind_speed_ms": 0, "wind_direction_deg": 5}))

    def test_missing_rain(self):
        self.assertIsNone(loss("rain_probability", 0, 1, {"rain_mm": float("nan")}))

    def test_wet(self):
        self.assertEqual(loss("rain_probability", .25, 0, {"rain_mm": .1})["candidate_sq"], .5625)

    def test_dry(self):
        self.assertEqual(loss("rain_probability", 0, .5, {"rain_mm": .09})["seven_day_sq"], .25)

    def test_temperature(self):
        self.assertEqual(loss("temperature_c", 22, 25, {"temperature_c": 23})["seven_day_sq"], 4)

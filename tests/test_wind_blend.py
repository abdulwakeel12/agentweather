import math
import unittest
from scripts.diagnostics.evaluate_wind_blend import HOUR, START, CANDIDATES, blend_mse, index


class WindTests(unittest.TestCase):
    def test_direct_mse(self):
        forecasts = [[0, 4, 5], [2, 3, 1], [1, 1, 1]]
        actual = [1, 2, 0]
        rmses = [math.sqrt(sum((x-y)**2 for x,y in zip(f,actual))/3) for f in forecasts]
        for weights in CANDIDATES.values():
            combined = [sum(w*x for w,x in zip(weights, row)) for row in zip(*forecasts)]
            expected = sum((x-y)**2 for x,y in zip(combined, actual))/3
            self.assertAlmostEqual(blend_mse(rmses, forecasts, weights), expected)

    def test_missing_pair(self):
        with self.assertRaises(ValueError):
            blend_mse([1]*3, [[1], [1], []], [0,.5,.5])

    def test_weights(self):
        with self.assertRaises(ValueError):
            blend_mse([1]*3, [[1]]*3, [.5,.5,.5])

    def setUp(self):
        self.rows = [dict(valid_time_utc=(START+i*HOUR).isoformat(),
                          prediction_time_utc=START.isoformat(),
                          baseline_source_time_utc=START.isoformat(),
                          wind_speed_ms_model="lstm", wind_speed_ms=1) for i in range(1,25)]

    def test_lag(self):
        self.assertEqual(len(index(self.rows, START, "persistence")), 24)
        with self.assertRaises(ValueError):
            index(self.rows, START, "previous_day")

    def test_invalid_speed(self):
        self.rows[0]["wind_speed_ms"] = -1
        with self.assertRaises(ValueError):
            index(self.rows, START, "selected_models")

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            index(self.rows+self.rows[:1], START, "selected_models")

import math
import unittest
from scripts.diagnostics.evaluate_uv_blend import HOUR, START, blend_mse, index, date


class UVTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(valid_time_utc=(START+i*HOUR).isoformat(),
                          prediction_time_utc=START.isoformat(),
                          uv_index_model="random_forest", uv_index=str(i/10))
                     for i in range(1, 25)]

    def test_direct_errors(self):
        a, b = [1, -2, 0], [-2, 1, 3]
        def rmse(errors):
            return math.sqrt(sum(e*e for e in errors)/len(errors))
        actual = blend_mse(rmse(a), rmse(b), [x-y for x,y in zip(a,b)])
        expected = rmse([0.25*x+0.75*y for x,y in zip(a,b)])**2
        self.assertAlmostEqual(actual, expected)

    def test_unordered(self):
        self.assertEqual(index(self.rows, START), index(self.rows[::-1], START))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            index(self.rows + self.rows[:1], START)

    def test_wrong_lag(self):
        self.rows[0]['baseline_source_time_utc'] = START.isoformat()
        with self.assertRaises(ValueError):
            index(self.rows, START)

    def test_naive(self):
        with self.assertRaises(ValueError):
            date('2026-12-09T01:00:00')

    def test_model_change(self):
        self.rows[0]['uv_index_model'] = 'other'
        with self.assertRaises(ValueError):
            index(self.rows, START)

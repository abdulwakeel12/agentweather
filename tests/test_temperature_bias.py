import unittest
from datetime import datetime, timezone, timedelta
from src.agentweather.models.temperature_bias import adjust_temperature, adjust_morning


class BiasTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 12, 15, 19, tzinfo=timezone.utc)

    def adjust(self, hour):
        return adjust_temperature(20, self.start + timedelta(hours=hour), model="sarimax")

    def test_midnight(self):
        self.assertAlmostEqual(self.adjust(0), 16.5155703706)

    def test_boundaries(self):
        for i, expected in enumerate([16.51557037, 18.84250425, 20.36492777, 18.14798766]):
            for hour in (6*i, 6*i+5):
                self.assertAlmostEqual(self.adjust(hour), expected)

    def test_timezone(self):
        local = self.start.astimezone(timezone(timedelta(hours=5)))
        self.assertEqual(self.adjust(0), adjust_temperature(20, local, model="sarimax"))

    def test_invalid_times(self):
        for t in [self.start.replace(tzinfo=None), self.start.replace(minute=30)]:
            with self.assertRaises(ValueError):
                adjust_temperature(20, t, model="sarimax")

    def test_invalid_values(self):
        for x in [float("nan"), float("inf"), -float("inf")]:
            with self.assertRaises(ValueError):
                adjust_temperature(x, self.start, model="sarimax")

    def test_other_models(self):
        with self.assertRaises(ValueError):
            adjust_temperature(20, self.start, model="previous_day")

    def test_selective_all_hours(self):
        for hour in range(24):
            t = self.start + timedelta(hours=hour)
            actual = adjust_morning(20, t, model='sarimax')
            self.assertEqual(actual, self.adjust(hour) if hour < 12 else 20.)

    def test_selective_boundary(self):
        noon = datetime(2026, 12, 15, 7, tzinfo=timezone.utc)
        self.assertEqual(adjust_morning(-1, noon, model='sarimax'), -1.)

    def test_selective_invalid(self):
        with self.assertRaises(ValueError):
            adjust_morning(float('nan'), self.start + timedelta(hours=14), model='sarimax')

    def test_selective_model(self):
        with self.assertRaises(ValueError):
            adjust_morning(20, self.start + timedelta(hours=14), model='other')

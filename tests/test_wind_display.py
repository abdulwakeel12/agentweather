import unittest
import pandas as pd
from deployment.wind_display import bearing, wind_summary


def row(angle, speed=2, valid=True):
    return dict(wind_speed_ms=speed, wind_direction_deg=angle,
                wind_direction_vector_valid=valid)


class WindDisplayTests(unittest.TestCase):
    def test_wrap(self):
        for a in (0, 1, 359, 360):
            self.assertTrue(bearing(row(a)).startswith("N "))
        self.assertEqual(bearing(row(359.99)), "N 0.0°")

    def test_sectors(self):
        for n, point in enumerate("N NE E SE S SW W NW".split()):
            self.assertEqual(bearing(row(45*n)).split()[0], point)
        self.assertEqual(bearing(row(22.5)), "NE 22.5°")

    def test_invalid(self):
        for r in [row(None), row(361), row(-3), row(float("nan")), row(90, valid=False),
                  row(90, valid="False"), row(90, -1), {}]:
            self.assertEqual(bearing(r), "Unavailable")

    def test_calm(self):
        self.assertEqual(bearing(row(90, 0)), "Calm")
        self.assertIn("Calm hours: 1", wind_summary(pd.DataFrame([row(None, 0)])))

    def test_summary(self):
        frame = pd.DataFrame([row(359), row(1), row(90), row(None)])
        self.assertIn("from N (2 of 3", wind_summary(frame))
        self.assertIn("N, E", wind_summary(frame.iloc[1:]))

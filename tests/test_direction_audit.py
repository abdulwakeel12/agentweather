import unittest
from scripts.diagnostics.evaluate_wind_direction import bearing, blend, error, ingest


class DirectionTests(unittest.TestCase):
    def test_wrap(self):
        self.assertEqual(error(359,1),2)
        self.assertEqual(error(1,359),2)
        self.assertEqual(error(0,180),180)

    def test_north(self):
        self.assertAlmostEqual(error(blend([359,0,1],[1/3]*3),0),0)

    def test_cancel(self):
        self.assertEqual(blend([10,130,250],[1/3]*3),10)

    def test_weighted(self):
        self.assertAlmostEqual(blend([0,90,90],[.6,.2,.2]),33.69006753)
        with self.assertRaises(ValueError):
            blend([0,90,180],[1,1,1])

    def test_invalid(self):
        for angle in [None, '', float('nan'), -1, 361]:
            self.assertIsNone(bearing(2,angle))
        self.assertIsNone(bearing(2,10,'False'))

    def test_calm(self):
        self.assertIsNone(bearing(0,90))
        self.assertEqual(bearing(.1,360),0)

    def test_units(self):
        with self.assertRaises(ValueError):
            ingest({},dict(utc_offset_seconds=0,hourly_units={'wind_speed_10m':'km/h'}))

import unittest

import numpy as np
import pandas as pd

from src.agentweather.models.horizon_shadow import COLS, OUT, night_adjust, predict


class HorizonTests(unittest.TestCase):
    def setUp(self):
        index = pd.date_range("2026-01-01", periods=1300, freq="h", tz="UTC")
        self.history = pd.DataFrame(1., index=index, columns=COLS+["wind_direction_deg","rain_mm"])
        self.history["rain_mm"] = (np.arange(len(index))%11 == 0).astype(float)

    def test_night(self):
        for h in (21, 23, 0, 3, 4):
            self.assertEqual(night_adjust(.016, pd.Timestamp("2026-12-16",tz="Asia/Karachi")+pd.Timedelta(hours=h)),0)

    def test_day(self):
        self.assertEqual(night_adjust(4.,pd.Timestamp("2026-12-16 07:00Z")),4.)

    def test_supported_leads(self):
        before = self.history.copy()
        for lead in (25,26,27):
            out, n, wet = predict(self.history,lead)
            self.assertEqual(n,len(before)-168-lead)
            self.assertEqual(wet,int(before.rain_mm.iloc[168+lead:].sum()))
            self.assertEqual(set(out),set(OUT))
            self.assertTrue(0 <= out['rain_probability'] <= 1)
            self.assertAlmostEqual(out['wind_direction_deg'],1.)
        pd.testing.assert_frame_equal(before,self.history)

    def test_no_short_lead(self):
        with self.assertRaises(ValueError):
            predict(self.history,24)

    def test_no_missing_input(self):
        self.history.iloc[-1,0] = np.nan
        with self.assertRaises(ValueError):
            predict(self.history,25)

    def test_single_class(self):
        self.history["rain_mm"] = 0
        with self.assertRaises(ValueError):
            predict(self.history,25)

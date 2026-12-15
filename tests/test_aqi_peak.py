import unittest
import numpy as np
import pandas as pd
from src.agentweather.models.aqi_peak import COLS, H, features, predict, score


class PeakTest(unittest.TestCase):
    def test_no_future_leak(self):
        d = pd.DataFrame(np.random.default_rng(33).uniform(20, 190, size=(750, 3)),
                         columns=COLS, index=pd.date_range("2025-11-01", periods=750, freq="h", tz="UTC"))
        def run():
            return predict(features(d), d.us_aqi.to_numpy(), 600, [600], 26)[0]
        before = run()
        d.iloc[601:] = 900
        np.testing.assert_allclose(before, run())

    def test_sparse(self):
        with self.assertRaises(ValueError):
            predict(np.ones((300, 2)), np.zeros(300), 299, [299], 3)

    def setUp(self):
        self.t = pd.Timestamp("2026-12-01T00:00Z")
        self.packet = dict(version=1, replay=False, threshold=151, trigger=.1, run_id="demo",
                           cutoff=self.t, issued=self.t+1.5*H, created=self.t+1.6*H, last_aqi=100,
                           rows=[dict(target=self.t+i*H, lead=i, probability=.1, flag=True)
                                 for i in range(3,27)])
        self.ref = pd.Series([151, 140, 172], index=self.t + np.arange(3,6)*H)

    def test_elapsed(self):
        rows = score([self.packet], self.ref, self.t+4*H)
        self.assertEqual(rows.actual.tolist(), [True, False])

    def test_replay(self):
        with self.assertRaises(ValueError):
            score([dict(self.packet, replay=True)], self.ref, self.t+26*H)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            score([self.packet]*2, self.ref, self.t+26*H)

    def test_late(self):
        with self.assertRaises(ValueError):
            score([dict(self.packet, created=self.t+2.1*H)], self.ref, self.t+26*H)

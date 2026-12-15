import unittest
import pandas as pd
from deployment.performance_summary import history, review_table


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame(dict(metric="x", model="previous_day", horizon_hours=range(1,25),
                                    rmse=range(1,25), mae=1, r2=-.3))
        self.row = dict(Output="us_aqi", Error=6, Reference=5, Measure="RMSE", Status="Flagged for review")

    def test_mean(self):
        self.assertEqual(history(self.df, "x").rmse.iloc[0], 12.5)

    def test_last(self):
        result = history(self.df, "x", 24)
        self.assertEqual(result.rmse.iloc[0], 24)
        self.assertAlmostEqual(result.r2.iloc[0], -.3)

    def test_missing(self):
        with self.assertRaises(ValueError):
            history(self.df.iloc[:-1], "x")

    def test_relative(self):
        self.assertAlmostEqual(review_table([self.row])["Difference (%)"].iloc[0], 20)

    def test_no_reference(self):
        for ref in (None, 0):
            result = review_table([dict(self.row, Reference=ref)])
            self.assertTrue(pd.isna(result["Difference (%)"].iloc[0]))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            review_table([self.row, self.row])

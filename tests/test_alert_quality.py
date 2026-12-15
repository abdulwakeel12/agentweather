import hashlib
import unittest
import pandas as pd
from alert_quality import summarize
from deployment.quality_view import scores
from src.agentweather.agents.hazard_rules import RULES


class QualityTests(unittest.TestCase):
    def setUp(self):
        origin = pd.Timestamp("2026-12-01T00:00Z")
        f = pd.DataFrame(20., index=range(24), columns=list(dict.fromkeys(r[0] for r in RULES)))
        f["valid_time_utc"] = pd.date_range(origin + pd.Timedelta(hours=1), periods=24, freq="h")
        f["horizon_hours"] = range(1,25)
        f["generated_at_utc"] = origin + pd.Timedelta(minutes=12)
        f.loc[:3, "us_aqi"] = [160,101,151,99]
        f.loc[3, "temperature_c"] = 5
        self.raw = f.to_csv(index=False).encode()
        self.meta = dict(input_hashes={"forecast.csv": hashlib.sha256(self.raw).hexdigest()},
                         forecast_generated_at_utc=f.generated_at_utc.iloc[0], input_cutoff_utc=origin,
                         checked_at_utc=origin + pd.Timedelta(hours=5))
        f.loc[:4, "us_aqi"] = [160,101,99,151,None]
        self.ref = f

    def replay(self):
        return summarize("demo", self.raw, self.ref.to_csv(index=False).encode(), self.meta)

    def test_counts(self):
        r = self.replay()
        review = scores([r], "Review").iloc[0]
        self.assertEqual(review.tolist()[2:], [1,1,1,0,1,"50.0%","50.0%"])
        elevated = scores([r], "Elevated").set_index("Condition")
        self.assertEqual(elevated.loc["Cold","Hits"], 1)
        self.assertEqual(elevated.loc["Heat","Recall"], "—")
        self.assertEqual(elevated.iloc[0]["Hits"], 0)

    def test_source_hash(self):
        self.raw += b" "
        with self.assertRaises(ValueError):
            self.replay()

    def test_duplicate_hour(self):
        self.ref = pd.concat([self.ref, self.ref.iloc[:1]])
        with self.assertRaises(ValueError):
            self.replay()

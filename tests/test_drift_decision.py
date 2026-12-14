import os
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from contextlib import chdir

from src.agentweather.monitoring.drift_decision import decide, git, shared_decision
from src.agentweather.monitoring.drift_log import events


def sample(source, now, ratio=1.6):
    return events(dict(source_sha256=source, time_utc=now.isoformat(),
                       retraining_triggered=False, metric_reviews=[
        dict(Output=name, Measure="RMSE", Error=ratio, Reference=1,
             Status="Flagged for review")
        for name in ["temperature_c", "us_aqi"]
    ]))


class Decisions(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(UTC)
        self.state = {"seen": {}}

    def check(self, source, mode="enabled", ratio=1.6, age=0):
        rows = sample(source, self.now - timedelta(hours=age), ratio)
        return decide(rows, self.state, mode, self.now)["decision"]

    def test_policy(self):
        self.assertEqual(self.check("a", "frozen"), "deferred_compute_frozen")
        self.assertEqual(self.check("a"), "duplicate")
        self.assertEqual(self.check("b", "disabled"), "disabled")
        self.assertEqual(self.check("c", ratio=1.1), "monitor")
        self.assertEqual(self.check("d", age=25), "outside_freshness_window")
        self.assertEqual(self.check("e"), "candidate_requested")
        self.assertEqual(self.check("f"), "cooldown")
        self.now += timedelta(hours=24)
        self.assertEqual(self.check("g"), "candidate_requested")

    def test_input(self):
        measures = ["absolute_standardized_mean_shift", "outside_training_range_fraction"]
        for passed in (False, True):
            rows = events(dict(agent_run_id=str(passed), generated_at_utc=self.now.isoformat(),
                screening_rules={key + "_gte": 0.2 for key in measures},
                quality_passed=passed, status="review_distribution_changes",
                metric_results=[dict(metric=name, screening_flag=True, reasons=[],
                                     **{key: 0.3 for key in measures})
                                for name in ("us_aqi", "humidity_pct")]))
            self.assertFalse(decide(rows[:1], {"seen": {}}, "enabled", self.now)["train"])
            self.assertEqual(decide(rows, self.state, "enabled", self.now)["train"], passed)

    def test_separate_runners(self):
        rows = sample("first", self.now - timedelta(minutes=1))
        with tempfile.TemporaryDirectory() as folder, chdir(folder):
            git("init", "--bare", "remote")
            for index, expected in enumerate(["candidate_requested", "duplicate", "cooldown"]):
                git("clone", "remote", str(index))
                with chdir(str(index)), patch.dict(os.environ, GITHUB_RUN_ID=str(index)):
                    if index == 2:
                        rows = sample("second", self.now)
                    result = shared_decision(rows, "enabled")
                    self.assertEqual(result["decision"], expected)
                    self.assertEqual(result["train"], index == 0)


if __name__ == "__main__":
    unittest.main()

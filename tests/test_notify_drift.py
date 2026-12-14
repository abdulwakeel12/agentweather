import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

from src.agentweather.monitoring.notify_drift import prepare, publish


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(UTC)
        self.decision = dict(batch="a"*64, flagged=["us_aqi", "humidity_pct"],
                             qualifying=["us_aqi"], decision="deferred_compute_frozen")
        self.issue = prepare(self.decision, "model_error", "https://example.org")
        self.entry = dict(body=self.issue["body"], user={"login": "github-actions[bot]"},
                          created_at=self.now.isoformat(), state="closed")

    def test_quiet(self):
        self.decision.update(flagged=[], qualifying=[])
        self.assertIsNone(prepare(self.decision, "model_error", "url"))

    def test_frozen(self):
        self.assertIn("deferred", self.issue["body"])
        api = Mock(side_effect=[[], {"html_url": "url"}])
        self.assertEqual(publish(self.issue, "model_error", api, self.now), "Created issue url")
        api.assert_called_with("", self.issue)

    def test_replay_after_close(self):
        api = Mock(return_value=[self.entry])
        result = publish(self.issue, "model_error", api, self.now + timedelta(days=2))
        self.assertIn("duplicate", result)
        api.assert_called_once()

    def test_cooldown(self):
        self.entry["body"] = self.entry["body"].replace("a"*64, "b"*64)
        api = Mock(return_value=[self.entry])
        self.assertIn("cooldown", publish(self.issue, "model_error", api, self.now))
        api.assert_called_once()

    def test_independent_input_flags(self):
        api = Mock(side_effect=[[self.entry], {"html_url": "url"}])
        issue = prepare(self.decision, "input_distribution", "url")
        self.assertIn("Created", publish(issue, "input_distribution", api, self.now))

    def test_reject_mentions(self):
        self.decision["flagged"].append("@someone")
        with self.assertRaises(ValueError):
            prepare(self.decision, "model_error", "url")

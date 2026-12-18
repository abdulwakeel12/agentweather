import unittest
from datetime import UTC, datetime
from tests.test_drift_decision import sample
from src.agentweather.monitoring.drift_decision import decide


class TriggerTests(unittest.TestCase):
    def test_one_metric_only_monitors(self):
        now = datetime.now(UTC)
        result = decide(sample('single',now)[:1], {'seen':{}}, 'enabled', now)
        self.assertEqual(result['decision'], 'monitor')
        self.assertFalse(result['train'])

    def test_exact_threshold(self):
        now = datetime.now(UTC)
        for ratio, expected in [(1.499,False),(1.5,True)]:
            result = decide(sample('boundary', now, ratio), {'seen':{}}, 'enabled', now)
            self.assertEqual(result['train'], expected)

    def test_frozen_does_not_consume_cooldown(self):
        now = datetime.now(UTC)
        state = {'seen':{}}
        frozen = decide(sample('frozen',now), state, 'frozen', now)
        self.assertFalse(frozen['train'])
        self.assertEqual(frozen['decision'], 'deferred_compute_frozen')
        self.assertTrue(decide(sample('fresh',now), state, 'enabled', now)['train'])

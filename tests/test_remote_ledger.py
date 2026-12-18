import os
import unittest
from unittest.mock import patch
from tests import test_ledger_context as context
from src.agentweather.agents.ledger_context import previous_ledger, compare
from restore_ledger import restore, build_ledger


class ReadTests(unittest.TestCase):
    def setUp(self):
        self.fx = context.Handoff()
        self.addCleanup(self.fx.doCleanups)
        self.fx.setUp()
        self.cache = self.fx.folder / 'ledger.csv'
        self.frame = build_ledger(self.fx.run)

    def read(self):
        with patch.dict(os.environ, AW_LEDGER_CACHE=str(self.cache)):
            return previous_ledger(self.fx.folder, self.fx.origin)

    def test_read_and_compare(self):
        with patch('restore_ledger.connect') as connect, patch('restore_ledger.read_with_retry', return_value=self.frame):
            restore(self.fx.folder, self.cache)
            connect.return_value.get_feature_group.return_value.insert.assert_not_called()
        prior = self.read()
        self.assertEqual(prior['source'], 'hopsworks')
        self.assertEqual(len(prior['rows']), 192)
        self.assertEqual(compare(prior, self.fx.frame)['hours'], 23)

    def test_missing_partial_and_conflicting(self):
        self.assertEqual(self.read()['source'], 'local_fallback')
        self.frame.iloc[1:].to_csv(self.cache, index=False)
        self.assertEqual(self.read()['source'], 'local_fallback')
        self.frame.loc[0,'forecast_value'] = 9876
        self.frame.to_csv(self.cache, index=False)
        self.assertEqual(self.read()['source'], 'local_fallback')

    def test_reject_before_caching(self):
        with patch('restore_ledger.connect'), patch('restore_ledger.read_with_retry', return_value=self.frame.iloc[1:]):
            with self.assertRaises(ValueError):
                restore(self.fx.folder, self.cache)
        self.assertFalse(self.cache.exists())

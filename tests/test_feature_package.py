"""Offline checks of dataset paths, shared imports and CLI compatibility."""
from pathlib import Path
import unittest

import backfill_history
import build_hourly_dataset as cli
import collect_recent_inputs
from src.agentweather.features import (
    build_annual_dataset as annual, build_historical_dataset as history,
    build_hourly_dataset as hourly, build_targets, impute_inputs, split_historical_data,
)


class FeaturePackageTests(unittest.TestCase):
    def test_output_paths(self):
        data = Path(__file__).resolve().parents[1] / "data"
        self.assertEqual(hourly.DATA_DIR, data)
        self.assertEqual(annual.DATA_DIR, data / "historical")
        self.assertEqual(history.DATA_DIR, data / "historical")
        self.assertEqual(build_targets.OUTPUT_DIR, data / "supervised")
        self.assertEqual(split_historical_data.OUTPUT_DIR, data / "splits")

    def test_shared_modules(self):
        self.assertIs(cli.main, hourly.main)
        self.assertIs(backfill_history.build_historical_dataset, history)
        self.assertIs(annual.BOUNDS, history.BOUNDS)
        self.assertIs(collect_recent_inputs.fill_inputs, impute_inputs.fill_inputs)
        self.assertIs(hourly.fill_inputs, impute_inputs.fill_inputs)

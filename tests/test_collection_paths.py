"""No API calls. Verify old CLI names and source-checkout paths."""
import unittest
from pathlib import Path
from unittest.mock import patch

from src.agentweather.data import air_quality, backfill_air_quality, backfill_weather


class CollectionPaths(unittest.TestCase):
    def test_hourly_entry_points(self):
        with patch("dotenv.load_dotenv"):
            import main
            import check_air_quality
            from src.agentweather.data import weather
        root = Path(__file__).resolve().parents[1]
        self.assertIs(main.main, weather.main)
        self.assertIs(check_air_quality.main, air_quality.main)
        self.assertEqual(air_quality.BASE_DIR, root)
        self.assertEqual(weather.BASE_DIR, root)

    def test_historical_paths(self):
        import backfill_history as job
        expected = Path(__file__).resolve().parents[1] / "data" / "historical"
        self.assertEqual(job.DATA_DIR, expected)
        self.assertIs(job.backfill_weather, backfill_weather)
        self.assertIs(job.backfill_air_quality, backfill_air_quality)
        for client in (backfill_weather, backfill_air_quality):
            self.assertEqual(client.OUTPUT_DIR, expected)

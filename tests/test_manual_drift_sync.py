import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from src.agentweather.monitoring import drift_log as log
from src.agentweather.monitoring.manual_drift_sync import run

class SyncTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.rows = log.events({
            "source_sha256": "a" * 64,
            "time_utc": "2026-12-10T12:00:00Z",
            "retraining_triggered": False,
            "metric_reviews": [{
                "Output": "us_aqi",
                "Measure": "RMSE",
                "Error": 10.5,
                "Reference": 5.48,
                "Status": "Flagged for review"
            }]
        })
        self.path = log.store(self.rows, Path(temp.name))

    @patch("src.agentweather.monitoring.drift_log.upload")
    def test_preview(self, upload):
        run(self.path)
        upload.assert_not_called()

    @patch("src.agentweather.monitoring.drift_log.upload")
    def test_wrong_confirmation(self, upload):
        with self.assertRaises(ValueError):
            run(self.path, "incorrect")
        upload.assert_not_called()

    @patch("src.agentweather.monitoring.drift_log.upload")
    def test_tampering(self, upload):
        text = self.path.read_text(encoding="utf-8")
        self.path.write_text(
            text.replace("Flagged", "Changed"),
            encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            run(self.path, self.path.stem)
        upload.assert_not_called()

    @patch("src.agentweather.monitoring.drift_log.upload")
    def test_confirmed_upload(self, upload):
        run(self.path, self.path.stem)
        upload.assert_called_once_with(self.rows)

if __name__ == "__main__":
    unittest.main()

import unittest
from datetime import UTC, datetime
from unittest.mock import patch

import requests
from src.agentweather.data.station_reference import reference


class StationTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, 10, tzinfo=UTC)
        self.data = dict(idx=11790, city={"geo": [24.86, 67]},
                         time={"iso": "2026-12-14T13:00:00+05:00"},
                         aqi="91", attributions=[{"name": "Test agency"}])
        mock = patch("src.agentweather.data.station_reference.requests.get")
        self.get = mock.start()
        self.addCleanup(mock.stop)
        self.get.return_value.status_code = 200
        self.get.return_value.json.return_value = dict(status="ok", data=self.data)

    def read(self):
        return reference(70, "fake", self.now)

    def test_boundary(self):
        source, value, status = self.read()
        self.assertIn("Test agency", source)
        self.assertEqual((value, status), (91, "fresh"))

    def test_local_time(self):
        self.data["time"] = dict(s="2026-12-14 14:00:00", tz="+05:00")
        self.assertEqual(self.read()[1], 91)

    def test_missing_token(self):
        self.assertEqual(reference(70, "")[1], 70)
        self.assertIsNone(reference(None, "")[1])
        self.get.assert_not_called()

    def test_bad_times(self):
        for stamp in ["2026-12-14T07:59:59Z", "2026-12-14T10:01:00Z", "2026-12-14T09:00"]:
            self.data["time"]["iso"] = stamp
            self.assertEqual(self.read()[1], 70)

    def test_invalid_values(self):
        for value in [True, "-", None, -1, "nan", "inf"]:
            self.data["aqi"] = value
            self.assertEqual(self.read()[1], 70)

    def test_wrong_station(self):
        self.data["city"]["geo"] = [23, 72]
        self.assertEqual(self.read()[1], 70)
        self.data["city"]["geo"] = [24.86, 67]
        self.data["idx"] = 10
        self.assertEqual(self.read()[1], 70)

    def test_failure(self):
        self.get.return_value.status_code = 403
        self.assertEqual(self.read()[1], 70)
        self.get.side_effect = requests.exceptions.Timeout("fake")
        self.assertEqual(self.read()[2], "request failed")

    def test_check_only(self):
        from src.agentweather.data import air_quality as app
        self.get.return_value.json.return_value = dict(
            current=dict(time="2026-12-14T10:00", us_aqi=70), latitude=25, longitude=67)
        with patch("sys.argv", ["check_air_quality.py", "--check-only"]),                 patch.object(app, "save_estimate") as save,                 patch.dict("os.environ", {"GITHUB_ACTIONS": "true", "AQICN_API_TOKEN": ""}):
            app.main()
            save.assert_not_called()

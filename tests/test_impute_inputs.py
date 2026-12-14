"""Offline tests for the collection and forecast input paths."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.agentweather.features import build_hourly_dataset as hourly
import collect_recent_inputs as collector
from build_features import make_features, read_history
from src.agentweather.features.impute_inputs import ELIGIBLE, fill_inputs, summarize


class GapTests(unittest.TestCase):
    def setUp(self):
        self.hours = pd.date_range("2026-01-01", periods=6, freq="h", tz="UTC")

    def test_no_future_or_chained_fill(self):
        frame = pd.DataFrame({k: [None, 10, None, None, None, 20] for k in ELIGIBLE},
                             index=self.hours)
        original = frame.copy()
        result, ages = fill_inputs(frame)
        pd.testing.assert_frame_equal(frame, original)
        for key in ELIGIBLE:
            self.assertEqual(ages[key].tolist(), [0, 0, 1, 2, 0, 0])
            self.assertEqual(result[key].dropna().tolist(), [10, 10, 10, 20])
        self.assertEqual(summarize(ages)["filled_cells"], 12)

    def test_elapsed_time(self):
        frame = pd.DataFrame({"temperature_c": [25, None]}, index=self.hours[[0, 3]])
        self.assertTrue(pd.isna(fill_inputs(frame)[0].iloc[1, 0]))

    def test_protected_fields(self):
        frame = pd.DataFrame({k: [10, None] for k in
                              ("wind_direction_deg", "rain_mm", "precipitation_mm",
                               "rain_api_1h", "snow_api_1h", "uv_index")}, index=self.hours[:2])
        pd.testing.assert_frame_equal(fill_inputs(frame)[0], frame)

    def test_bad_data(self):
        for index in (self.hours[::-1], self.hours.tz_localize(None), self.hours[[0, 0]]):
            with self.assertRaises(ValueError):
                fill_inputs(pd.DataFrame(index=index))
        with self.assertRaises(ValueError):
            fill_inputs(pd.DataFrame({"us_aqi": [10, float("inf")]}, index=self.hours[:2]))

    def test_hourly_merge(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(hourly, "DATA_DIR", Path(folder)):
            raw = Path(folder) / "weather_observations.csv"
            raw.write_text("observed_at_utc,temperature_c\n2026-01-01T00:00:00Z,26\n")
            original = raw.read_bytes()
            air = Path(folder) / "air_quality_estimates.csv"
            air.write_text("valid_time_utc,us_aqi\n2026-01-01T01:00:00Z,92\n")
            hourly.main()
            result = pd.read_csv(Path(folder) / "hourly_dataset.csv")
            self.assertEqual(result.temperature_c.tolist(), [26, 26])
            self.assertEqual(result.temperature_c_imputed_age_h.tolist(), [0, 1])
            self.assertFalse(result.weather_available.iloc[1])
            self.assertTrue(pd.isna(result.us_aqi.iloc[0]))
            self.assertEqual(raw.read_bytes(), original)

    def test_snapshot_rejections(self):
        for values in ([None, 1, 1, 1, 1, 1], [1, None, None, None, 1, 1]):
            data = dict(time=self.hours, temperature_2m=values)
            payload = dict(latitude=25, longitude=67, hourly=data, hourly_units={}, utc_offset_seconds=0)
            with self.assertRaisesRegex(ValueError, "unresolved"):
                collector.validate_source(payload, {"temperature_2m": "temperature_c"}, {}, self.hours)

    def test_snapshot_to_features(self):
        def mock_fetch(url, params, raw_path):
            weather = "weather_response" in raw_path.name
            units = collector.WEATHER_UNITS if weather else collector.AIR_UNITS
            data = {key: [5.0] * 169 for key in units}
            times = pd.date_range(end=pd.Timestamp.now(tz="UTC").floor("h") - pd.Timedelta(hours=1),
                                  periods=169, freq="h")
            data["time"] = times.strftime("%Y-%m-%dT%H:%M").tolist()
            data["temperature_2m" if weather else "us_aqi"][-1] = None
            payload = dict(hourly=data, hourly_units={k: next(iter(v)) for k, v in units.items()},
                           utc_offset_seconds=0, latitude=25, longitude=67)
            raw_path.write_text(json.dumps(payload))
            return payload, dict(grid_latitude=25, grid_longitude=67, retrieved_at_utc=times[-1].isoformat())

        with tempfile.TemporaryDirectory() as folder, patch.object(collector, "BASE_DIR", Path(folder)):
            with patch.object(collector, "fetch_source", mock_fetch):
                self.assertEqual(collector.main(), 0)
            path, = Path(folder).glob("data/recent_inputs/*/recent_hourly_inputs.csv")
            inputs = read_history(path)
            self.assertEqual(inputs.temperature_c_imputed_age_h.iloc[-1], 1)
            self.assertEqual(inputs.us_aqi_imputed_age_h.iloc[-1], 1)
            audit = json.loads(path.with_name("manifest.json").read_text())["imputation"]
            self.assertEqual(audit["air_quality"]["filled_cells"], 1)
            self.assertEqual(make_features(inputs).shape, (1, 147))


if __name__ == "__main__":
    unittest.main()

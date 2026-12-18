import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
import sklearn
from sklearn.dummy import DummyRegressor

import rolling_ridge as r
from build_features import METRICS


class FakeBundle:
    def __init__(self, root):
        pass

    def forecast(self, origin, features, history):
        return pd.DataFrame({'horizon_hours': range(1,25),
                             **{m: 10 if m == 'wind_speed_ms' else 30 for m in r.METRICS}})


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.scores = pd.DataFrame([
            (m, method, h, 168, value, value)
            for m in r.ELIGIBLE for h in range(1,25)
            for method, value in [('ridge_candidate', 9.5), ('previous_day', 10), ('selected_models', 10)]
        ], columns=['metric','method','horizon_hours','origins_scored','mae','rmse'])

    def test_threshold(self):
        self.assertTrue(all(d['eligible_for_review'] for d in r.choose(self.scores)))

    def test_rejections(self):
        for key, val in [('rmse',10), ('mae',11), ('rmse',9.6)]:
            s = self.scores.copy()
            s.loc[s.method.eq('ridge_candidate'), key] = val
            self.assertFalse(any(d['eligible_for_review'] for d in r.choose(s)))

    def test_bad_data(self):
        s = self.scores
        for bad in [s.iloc[1:], pd.concat([s,s]), s.assign(mae=float('nan')), s.assign(origins_scored=167)]:
            with self.assertRaises(ValueError):
                r.choose(bad)

    def test_window(self):
        end = pd.Timestamp('2026-12-01T23:00Z')
        origins = r.window(end)
        self.assertEqual(len(origins), 168)
        self.assertEqual(origins[0]-end, pd.Timedelta(hours=25))

    @patch.object(r, 'registry_files', return_value={})
    @patch.object(r, 'AgentWeatherForecaster', FakeBundle)
    def test_local_round_trip(self, files):
        end = pd.Timestamp('2026-12-01T23:00Z')
        hours = pd.date_range(r.window(end)[0]-pd.Timedelta(hours=168), periods=360, freq='h')
        history = pd.DataFrame(10., index=hours, columns=METRICS+['wind_direction_deg'])
        history.index.name = 'hour_utc'
        history['us_aqi'] = [10 + (i%48 >= 24)*6 for i in range(360)]
        history['weather_source'] = 'open_meteo_era5'
        history['air_source'] = 'open_meteo_cams_global'
        x = r.make_features(history).iloc[:1]
        y = pd.DataFrame(13., index=x.index, columns=r.TARGET_COLUMNS)
        dummy = DummyRegressor().fit(x,y)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            history.to_csv(p/'history.csv')
            binary = p/'candidate.joblib'
            joblib.dump(dict(training_data_provenance={'source':'hopsworks'}, validation_end=str(end),
                             sklearn_version=sklearn.__version__, feature_columns=list(x),
                             target_columns=r.TARGET_COLUMNS, pipelines_by_alpha={1:dummy},
                             selected_alpha_by_metric=dict.fromkeys(r.METRICS,1),
                             bounds=dict.fromkeys(r.METRICS,(0,100))), binary)
            status = p/'status.json'
            status.write_text(json.dumps(dict(status='candidate_saved',candidate=tmp,candidate_sha256=r.digest(binary))))
            r.run(status,p,p/'history.csv',p/'result')
            plan = p/'result/selection.json'
            selected = r.load_selected(plan)
            self.assertEqual(selected.winners,['us_aqi'])
            out = selected.forecast(x.index[0],x,history.loc[:x.index[0]])
            self.assertTrue(out.us_aqi.eq(13).all() and out.wind_speed_ms.eq(10).all())
            binary.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                r.load_selected(plan)

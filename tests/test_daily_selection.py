import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
import sklearn
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import ridge_registry as registry

import rolling_ridge as r
import daily_selection as daily
from build_features import METRICS


class FakeBundle:
    def __init__(self, root):
        pass

    def forecast(self, origin, features, history, *, evaluation_only=False):
        return pd.DataFrame({'horizon_hours': range(1,25),
                             **{m: 10 if m == 'wind_speed_ms' else 30 for m in (r.ELIGIBLE if evaluation_only else r.METRICS)}})


class DailyTests(unittest.TestCase):
    def test_missing_or_overlapping(self):
        frame = pd.DataFrame({'x':range(360)},index=pd.date_range('2026-12-01', periods=360, freq='h',tz='UTC'))
        for train, test in [(frame[:169], frame[168:]), (frame[:168], frame[169:]), (frame[:167], frame[168:])]:
            with self.assertRaises(ValueError):
                daily.combine(train,test,'2026-12-08')

    def test_failed_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'status.json'
            p.write_text('{"status":"failed"}')
            with self.assertRaises(ValueError):
                daily.evaluate(p)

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
        dummy = Pipeline([('scaler',StandardScaler()),('ridge',Ridge())]).fit(x,y)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/'references').mkdir()
            (p/'holdout').mkdir()
            history.iloc[:168].to_csv(p/'references/history.csv')
            history.iloc[168:].to_csv(p/'holdout/history.csv')
            binary = p/'candidate.joblib'
            joblib.dump(dict(training_data_provenance={'source':'hopsworks'}, validation_end=str(end),
                             sklearn_version=sklearn.__version__, feature_columns=list(x),
                             target_columns=r.TARGET_COLUMNS, pipelines_by_alpha={1:dummy},
                             selected_alpha_by_metric=dict.fromkeys(r.METRICS,1),
                             bounds=dict.fromkeys(r.METRICS,(0,100))), binary)
            status = p/'status.json'
            status.write_text(json.dumps(dict(status='candidate_saved',candidate=tmp,selection_start='2026-12-03',selection_end_inclusive='2026-12-10',outcome_end_exclusive='2026-12-03',candidate_sha256=r.digest(binary))))
            with patch('ridge_registry.pointer', return_value=None), patch.dict(daily.os.environ, {'GITHUB_STEP_SUMMARY':''}), patch.object(daily,'command'), patch.object(daily,'BUNDLE',p):
                daily.evaluate(status)
                with patch.object(registry,'registry'), patch.object(registry,'publish') as save:
                    save.return_value = {'version':2}
                    registry.promote(p)
                    winners = save.call_args.args[2]
                    self.assertEqual(list(winners), ['us_aqi'])
                # Identical future candidates must not displace the promoted model.
                with patch.object(registry,'active',return_value=winners), patch.object(registry,'pointer',return_value={'version':2}):
                    r.run(status,p,p/'selection_history.csv',p/'repeat',eligible_only=True)
                self.assertEqual(json.loads((p/'repeat/selection.json').read_text())['winners'],[])
            self.assertFalse(json.loads((p/'selection_status.json').read_text())['deployed'])
            self.assertEqual(len(pd.read_csv(p/'selection/scores.csv')),144)
            plan = p/'selection/selection.json'
            selected = r.load_selected(plan)
            self.assertEqual(selected.winners,['us_aqi'])
            out = selected.forecast(x.index[0],x,history.loc[:x.index[0]])
            self.assertTrue(out.us_aqi.eq(13).all() and out.wind_speed_ms.eq(10).all())
            diagnostic = p/'diagnostic'
            with self.assertRaises(ValueError):
                r.diagnose(binary, '0'*64, p, p/'selection_history.csv', diagnostic)
            self.assertFalse(diagnostic.exists())
            r.diagnose(binary, r.digest(binary), p, p/'selection_history.csv', diagnostic)
            report = json.loads((diagnostic/'diagnostic.json').read_text())
            self.assertTrue(report['diagnostic_only'])
            self.assertEqual(len(report['comparisons']), 4)
            self.assertFalse((diagnostic/'selection.json').exists())
            self.assertNotIn('winners', report)
            binary.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                r.load_selected(plan)

    def test_full_review_keeps_daily_policy(self):
        methods = ('ridge_candidate', 'selected_models', 'previous_day')
        metrics = (*r.ELIGIBLE, 'temperature_c', 'humidity_pct')
        scores = pd.DataFrame([
            dict(metric=m, method=k, horizon_hours=h, origins_scored=168,
                 rmse=19 if k == 'ridge_candidate' else 20, mae=10)
            for m in metrics for k in methods for h in range(1, 25)])
        self.assertEqual([d['metric'] for d in r.choose(scores)], list(r.ELIGIBLE))
        review = r.choose(scores, full_review=True)
        self.assertEqual([d['metric'] for d in review if d['eligible_for_review']], list(metrics))
        scores.loc[scores.metric.eq('humidity_pct') & scores.method.eq('ridge_candidate'), 'mae'] = 11
        self.assertFalse(r.choose(scores, full_review=True)[-1]['eligible_for_review'])
        with self.assertRaises(ValueError):
            r.choose(scores.iloc[:-1], full_review=True)

    def test_real_forecaster_subset(self):
        from forecast import AgentWeatherForecaster
        from unittest.mock import Mock
        import numpy as np
        forecaster = AgentWeatherForecaster.__new__(AgentWeatherForecaster)
        forecaster.plan = {'selected_models': {m: {'model':'random_forest'} for m in r.ELIGIBLE}}
        forest = Mock()
        forest.predict.return_value = np.ones((1,24))
        artifact = dict(feature_columns=['x'], models_by_metric=dict.fromkeys(r.ELIGIBLE,forest),
                        bounds=dict.fromkeys(r.ELIGIBLE,(0,100)),
                        target_columns_by_metric={m:[f'{m}_t_plus_{h}h' for h in range(1,25)] for m in r.ELIGIBLE})
        forecaster.artifact = Mock(return_value=artifact)
        stamp = pd.Timestamp('2026-12-01T00:00Z')
        x = pd.DataFrame({'x':[1]}, index=[stamp])
        out = forecaster.forecast(stamp,x,x,evaluation_only=True)
        self.assertEqual(list(out), ['horizon_hours', *r.ELIGIBLE])
        self.assertEqual(len(out),24)

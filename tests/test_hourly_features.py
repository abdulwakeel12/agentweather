import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

import hourly_features as hf
from build_features import METRICS, make_features


class Features(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        ts = pd.date_range('2026-11-30T19:00Z', periods=169, freq='h', name='hour_utc')
        self.h = pd.DataFrame(1., index=ts, columns=METRICS+['wind_direction_deg'])
        self.h['temperature_c'] = np.arange(169.)
        self.h['weather_source'] = 'gfs'
        self.h['air_source'] = 'cams'
        self.f = make_features(self.h)
        self.f.to_csv(self.run/'features.csv')
        self.save()

    def save(self):
        path = self.run/'input_history.csv'
        self.h.to_csv(path)
        self.log = dict(run_id=self.run.name, input_cutoff_utc=str(self.h.index[-1]),
                        generated_at_utc=str(self.h.index[-1]), status='success',
                        input_history_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (self.run/'execution_log.json').write_text(json.dumps(self.log))

    def test_exact_features(self):
        row = hf.build(self.run).iloc[0]
        self.assertEqual(row.temperature_c_lag_168h,0)
        self.assertEqual(row.temperature_c_mean_previous_3h,166)
        self.assertEqual(row.temperature_c_change_1h,1)
        self.assertEqual((row.local_hour,row.local_day,row.local_month),(0,8,12))

    def test_edited_features(self):
        self.f.iloc[0,1] += 1
        self.f.to_csv(self.run/'features.csv')
        with self.assertRaises(ValueError):
            hf.build(self.run)

    def test_stale_cutoff(self):
        self.log['input_cutoff_utc'] = str(self.h.index[-2])
        (self.run/'execution_log.json').write_text(json.dumps(self.log))
        with self.assertRaises(ValueError):
            hf.build(self.run)

    def test_missing_hour(self):
        self.h = self.h.drop(self.h.index[20])
        self.save()
        with self.assertRaises(ValueError):
            hf.build(self.run)

    def test_replay_and_conflict(self):
        row = hf.build(self.run)
        other = row.assign(run_id='rerun')
        self.assertTrue(hf.check(row,other,'record_id',('run_id',)).empty)
        with self.assertRaises(ValueError):
            hf.check(row,other.assign(us_aqi_current=222),'record_id',('run_id',))
        with self.assertRaises(ValueError):
            hf.check(pd.concat([row,row]),row,'record_id')

    @patch('sync_retraining_snapshot.read_with_retry')
    def test_write_readback_and_replay(self, read):
        row = hf.build(self.run)
        group = Mock(online_enabled=False,primary_key=['record_id'],event_time='hour_utc')
        group.__getitem__ = Mock()
        read.side_effect = [row.iloc[:0],row,row]
        self.assertEqual(hf.append_verified(group,row),1)
        self.assertEqual(hf.append_verified(group,row),0)
        group.insert.assert_called_once()

    @patch('sync_retraining_snapshot.read_with_retry')
    def test_no_retry_after_missing_readback(self, read):
        row = hf.build(self.run)
        group = Mock(online_enabled=False,primary_key=['record_id'],event_time='hour_utc')
        group.__getitem__ = Mock()
        read.return_value = row.iloc[:0]
        with self.assertRaises(ValueError):
            hf.append_verified(group,row,fresh=True)
        group.insert.assert_called_once()

    @patch('sync_retraining_snapshot.read_with_retry')
    def test_raw_weather(self, read):
        group = Mock(online_enabled=False,primary_key=['record_id'],event_time='observed_at_utc')
        original = pd.DataFrame(dict(record_id=['x'], observed_at_utc=['2026-12-01T00:00Z'],
            retrieved_at_utc=['2026-12-01T00:01Z'], rain_api_1h=[np.nan], temperature_c=[20.]))
        read.return_value = original
        local = original.assign(retrieved_at_utc='2026-12-01T00:05Z')
        self.assertEqual(hf.append_verified(group,local,weather=True),0)
        with self.assertRaises(ValueError):
            hf.append_verified(group,local.assign(rain_api_1h=0.),weather=True)
        group.insert.assert_not_called()

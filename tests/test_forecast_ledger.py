"""Offline ledger tests; no Hopsworks credentials or network requests."""
import json
import sys
import tempfile
import types
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.agentweather.storage import forecast_ledger as ledger


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name) / '20261205T155723503772_e3fcb008'
        self.run.mkdir()
        self.origin = pd.Timestamp(datetime.now(UTC) - timedelta(days=3)).floor('h')
        self.generated = self.origin + timedelta(hours=1, minutes=10)
        log = {
            'run_id': self.run.name, 'status': 'success',
            'mode': 'experimental_mixed_source', 'forecast_rows': 24, 'baseline_rows': 48,
            'input_cutoff_utc': self.origin.isoformat(), 'generated_at_utc': self.generated.isoformat(),
            'model_provenance': {'source': 'hopsworks_registry', 'model_version': 1, 'bundle_id': 'a'*64},
            'evaluation_plan_sha256': 'b'*64,
            'selected_models': {m: {'model': 'test_model', 'directory': 'test'} for m in ledger.METRICS},
        }
        (self.run/'execution_log.json').write_text(json.dumps(log))
        records = []
        baselines = []
        for h in range(1,25):
            row = {
                'horizon_hours': h, 'prediction_time_utc': self.origin.isoformat(),
                'valid_time_utc': (self.origin+timedelta(hours=h)).isoformat(),
                'generated_at_utc': self.generated.isoformat(),
                'forecast_mode': 'experimental_mixed_source',
                'wind_direction_vector_valid': True,
                **{metric: .5 for metric in ledger.METRICS},
            }
            records.append(row)
            for method in ['persistence','previous_day']:
                baseline = dict(row, baseline=method, forecast_generated_at_utc=self.generated.isoformat())
                baselines.append(baseline)
        pd.DataFrame(records).to_csv(self.run/'forecast.csv',index=False)
        pd.DataFrame(baselines).to_csv(self.run/'baseline_predictions.csv',index=False)

    def alter(self, filename, change):
        path = self.run/filename
        frame = pd.read_csv(path)
        change(frame)
        frame.to_csv(path,index=False)

    def test_counts_identity_timing(self):
        a = ledger.build_ledger(self.run)
        b = ledger.build_ledger(self.run)
        pd.testing.assert_frame_equal(a,b)
        self.assertEqual(len(a),576)
        self.assertEqual(a.record_id.nunique(),576)
        self.assertFalse(a.loc[a.horizon_hours.le(2),'prospective_interval'].any())
        self.assertTrue(a.loc[a.horizon_hours.ge(3),'prospective_interval'].all())
        self.assertEqual(len(ledger.verify_rows(a,a)),0)

    def test_missing_wind_preserved(self):
        def change(f):
            f.loc[0,'wind_direction_deg']=float('nan')
            f.loc[0,'wind_direction_vector_valid']=False
        self.alter('forecast.csv',change)
        a=ledger.build_ledger(self.run)
        self.assertEqual(a.forecast_value.isna().sum(),1)
        self.assertIn('unavailable_invalid_vector',a.value_status.tolist())
        ledger.verify_rows(a,a)

    def test_missing_other_metric_rejected(self):
        self.alter('forecast.csv',lambda f:f.__setitem__('temperature_c',float('nan')))
        with self.assertRaises(ValueError): ledger.build_ledger(self.run)

    def test_invalid_horizons_rejected(self):
        self.alter('forecast.csv',lambda f:f.__setitem__('horizon_hours',1))
        with self.assertRaises(ValueError): ledger.build_ledger(self.run)

    def test_conflicting_remote_value_rejected(self):
        a=ledger.build_ledger(self.run); b=a.copy(); b.loc[0,'forecast_value']=99
        with self.assertRaises(ValueError): ledger.verify_rows(b,a)

    def test_partial_and_duplicate_remote(self):
        a=ledger.build_ledger(self.run)
        self.assertEqual(len(ledger.verify_rows(a.iloc[:10],a,complete=False)),566)
        with self.assertRaises(ValueError): ledger.verify_rows(a.iloc[:10],a)
        with self.assertRaises(ValueError): ledger.verify_rows(pd.concat([a,a.iloc[:1]]),a)

    def test_failed_run_rejected(self):
        p=self.run/'execution_log.json'; log=json.loads(p.read_text());log['status']='failed';p.write_text(json.dumps(log))
        with self.assertRaises(ValueError):ledger.build_ledger(self.run)

    def test_remote_upload_then_no_write_replay(self):
        frame=ledger.build_ledger(self.run)
        group=FakeGroup(frame)
        fs=FakeStore(group)
        feature_module=types.ModuleType('hsfs.feature')
        feature_module.Feature=lambda name,**kw:types.SimpleNamespace(name=name,**kw)
        sync_module=types.ModuleType('sync_retraining_snapshot')
        sync_module.read_with_retry=lambda query,name:query.read()
        with patch.dict(sys.modules,{'hsfs.feature':feature_module,'sync_retraining_snapshot':sync_module}):
            receipt=ledger.sync_ledger(fs,frame,upload=True)
            self.assertEqual(receipt['status'],'verified')
            self.assertEqual(group.writes,1)
            ledger.sync_ledger(fs,frame,upload=True)
            ledger.sync_ledger(fs,frame,upload=False)
            self.assertEqual(group.writes,1)
            group.data.loc[0,'model_name']='conflict'
            with self.assertRaises(ValueError):ledger.sync_ledger(fs,frame,upload=True)
            self.assertEqual(group.writes,1)

    def test_write_failure_not_retried(self):
        frame=ledger.build_ledger(self.run)
        group=FakeGroup(frame);group.fail=True
        fs=FakeStore(group)
        feature_module=types.ModuleType('hsfs.feature')
        feature_module.Feature=lambda name,**kw:types.SimpleNamespace(name=name,**kw)
        sync_module=types.ModuleType('sync_retraining_snapshot')
        sync_module.read_with_retry=lambda query,name:query.read()
        with patch.dict(sys.modules,{'hsfs.feature':feature_module,'sync_retraining_snapshot':sync_module}):
            with self.assertRaises(TimeoutError):ledger.sync_ledger(fs,frame,upload=True)
            self.assertEqual(group.writes,1)


class FakeGroup:
    name=ledger.GROUP
    version=ledger.VERSION
    description=ledger.DESCRIPTION
    online_enabled=False
    primary_key=['record_id']
    event_time='generated_event_time'
    fail=False
    def __init__(self,frame): self.data=frame.iloc[:0].copy();self.writes=0
    def __getitem__(self,key): return key
    def select_all(self): return self
    def filter(self,condition): return self
    def read(self): return self.data.copy()
    def insert(self,frame,**kwargs):
        self.writes+=1
        if self.fail:raise TimeoutError('simulated ambiguous write')
        self.data=pd.concat([self.data,frame],ignore_index=True)


class FakeStore:
    def __init__(self,group):self.group=group;self.exists=False
    def get_feature_groups(self):return [self.group] if self.exists else []
    def get_feature_group(self,**kwargs):return self.group
    def create_feature_group(self,**kwargs):self.exists=True;return self.group


if __name__=='__main__':unittest.main(verbosity=2)

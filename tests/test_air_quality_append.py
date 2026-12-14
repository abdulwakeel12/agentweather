"""Offline checks of new-ID-only ingestion; no API requests or remote writes."""
import unittest
from unittest.mock import patch

import pandas as pd

from src.agentweather.storage.upload_air_quality import append_new_records, prepare_batch


def row(identity, hour, value=10):
    return {'record_id':identity, 'valid_time_utc':pd.Timestamp(hour,tz='UTC'),
            'retrieved_at_utc':pd.Timestamp(hour,tz='UTC')+pd.Timedelta(minutes=15),
            'source':'open_meteo_cams_global','data_type':'modelled_estimate',
            'us_aqi':float(value),'pm2_5_ug_m3':2.0,'pm10_ug_m3':3.0,'uv_index':0.0,
            'requested_latitude':24.86,'requested_longitude':67.0,
            'grid_latitude':24.9,'grid_longitude':67.0}


class Group:
    online_enabled=False
    primary_key=['record_id']
    event_time='valid_time_utc'
    def __init__(self,frame):self.frame=frame.copy();self.writes=[];self.fail=False;self.materialize=True
    def read(self):return self.frame.copy()
    def insert(self,frame,operation,wait):
        self.writes.append(frame.copy())
        assert operation=='insert' and wait is True
        if self.fail:raise TimeoutError('simulated job failure')
        if self.materialize:self.frame=pd.concat([self.frame,frame],ignore_index=True)


class AppendTests(unittest.TestCase):
    def setUp(self):
        self.old=pd.DataFrame([row('old','2026-12-01 10:00')])
        self.new=pd.DataFrame([row('new','2026-12-01 11:00')])
        self.group=Group(self.old)

    def test_new_batch_preserves_old(self):
        r=append_new_records(self.group,self.new)
        self.assertEqual(r['new_rows'],1);self.assertEqual(r['remote_rows_after'],2)
        self.assertEqual(self.group.writes[0].record_id.tolist(),['new'])

    def test_replay_no_write(self):
        r=append_new_records(self.group,self.old)
        self.assertEqual(r['new_rows'],0);self.assertEqual(len(self.group.writes),0)

    def test_mixed_batch_only_inserts_new(self):
        r=append_new_records(self.group,pd.concat([self.old,self.new],ignore_index=True))
        self.assertEqual(r['new_rows'],1)
        self.assertEqual(self.group.writes[0].record_id.tolist(),['new'])

    def test_later_retrieval_retains_stored_timestamp(self):
        batch=self.old.copy();batch['retrieved_at_utc']+=pd.Timedelta(minutes=30)
        append_new_records(self.group,batch)
        self.assertEqual(len(self.group.writes),0)
        pd.testing.assert_frame_equal(self.group.frame,self.old)

    def test_changed_measurement_stops_before_write(self):
        batch=self.old.copy();batch['us_aqi']=99.0
        with self.assertRaises(ValueError):append_new_records(self.group,batch)
        self.assertEqual(len(self.group.writes),0)

    def test_missing_readback_is_failure(self):
        self.group.materialize=False
        with self.assertRaises(ValueError):append_new_records(self.group,self.new)
        self.assertEqual(len(self.group.writes),1)

    def test_job_failure_not_retried(self):
        self.group.fail=True
        with self.assertRaises(TimeoutError):append_new_records(self.group,self.new)
        self.assertEqual(len(self.group.writes),1)

    def test_duplicate_remote_rejected(self):
        self.group.frame=pd.concat([self.old,self.old],ignore_index=True)
        with self.assertRaises(ValueError):append_new_records(self.group,self.new)
        self.assertEqual(len(self.group.writes),0)

    def test_empty_existing_table_stops(self):
        self.group.frame=self.old.iloc[:0]
        with self.assertRaises(ValueError):append_new_records(self.group,self.new)
        self.assertEqual(len(self.group.writes),0)

    def test_nonfinite_local_rejected(self):
        batch=self.new.drop(columns='record_id');batch['us_aqi']=float('inf')
        with patch('src.agentweather.storage.upload_air_quality.prepare_source',return_value=batch),self.assertRaises(ValueError):
            prepare_batch()


if __name__=='__main__':unittest.main(verbosity=2)

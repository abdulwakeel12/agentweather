"""Offline audit logging and synchronization tests. No API calls."""
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.agentweather.agents import groq_editor as editor
from src.agentweather.storage import sync_agent_logs as audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.run=Path(self.temp.name)/'20261205T155723503772_e3fcb008';self.run.mkdir()
        self.path=self.run/'llm_calls.jsonl'
        self.env=patch.dict(os.environ,{'GROQ_API_KEY':'gsk_private_example_12345678'})
        self.env.start();self.addCleanup(self.env.stop)

    def call(self,post=None,enabled=True):
        return editor.arrange_sentences(['Temperature: 25 C.','Humidity: 50%.'],
            role='forecast_report',run_id=self.run.name,log_path=self.path,
            enabled=enabled,post=post)

    def response(self,body='{"choices":[{"message":{"content":"{\\"order\\":[1,0]}"}}]}',status=200):
        return types.SimpleNamespace(status_code=status,response_text=body,response_truncated=False,json=lambda:json.loads(body))

    def test_success_full_audit_compact_metadata(self):
        ordered,info=self.call(lambda *a,**k:self.response())
        frames,status=audit.load_events(self.run)
        self.assertEqual(status,'validated');self.assertEqual(len(frames['calls']),2)
        self.assertTrue(frames['failures'].empty)
        record=json.loads(frames['calls'].event_json.iloc[-1])
        self.assertEqual(record['status'],'success')
        self.assertIn('Temperature: 25 C.',record['request_payload']['messages'][1]['content'])
        self.assertIn('choices',record['response_body'])
        self.assertNotIn('request_payload',info)
        self.assertNotIn(os.environ['GROQ_API_KEY'],self.path.read_text())
        self.assertEqual(ordered[0],'Humidity: 50%.')

    def test_http_failure_redacted_and_separate_file(self):
        key=os.environ['GROQ_API_KEY']
        self.call(lambda *a,**k:self.response('error: '+key,status=429))
        frames,_=audit.load_events(self.run)
        self.assertEqual(len(frames['failures']),1)
        self.assertTrue((self.run/'llm_failures.jsonl').is_file())
        self.assertNotIn(key,self.path.read_text())
        self.assertNotIn(key,(self.run/'llm_failures.jsonl').read_text())
        record=json.loads(frames['failures'].event_json.iloc[0])
        self.assertEqual(record['fallback_reason'],'http_429')
        self.assertIn('[REDACTED]',record['response_body'])

    def test_timeout_has_no_invented_response(self):
        def fail(*a,**k):raise TimeoutError('sensitive exception')
        self.call(fail)
        frames,_=audit.load_events(self.run)
        record=json.loads(frames['failures'].event_json.iloc[0])
        self.assertIsNone(record['response_body'])
        self.assertEqual(record['fallback_reason'],'timeout')
        self.assertNotIn('sensitive exception',self.path.read_text())

    def test_malformed_body_preserved(self):
        self.call(lambda *a,**k:self.response('not-json'))
        frames,_=audit.load_events(self.run)
        record=json.loads(frames['failures'].event_json.iloc[0])
        self.assertEqual(record['response_body'],'not-json')
        self.assertEqual(record['fallback_reason'],'invalid_response')

    def test_disabled_not_failed_missing_key_is_config_failure(self):
        self.call(enabled=False)
        frames,_=audit.load_events(self.run)
        self.assertTrue(frames['failures'].empty)
        with patch.dict(os.environ,{'GROQ_API_KEY':''}):self.call()
        frames,_=audit.load_events(self.run)
        self.assertEqual(len(frames['failures']),1)

    def test_unfinished_and_legacy(self):
        self.call(lambda *a,**k:self.response())
        lines=self.path.read_text().splitlines()
        self.path.write_text(lines[0]+'\n')
        frames,_=audit.load_events(self.run)
        self.assertEqual(len(frames['calls']),1);self.assertTrue(frames['failures'].empty)
        self.path.write_text(json.dumps({'event':'skipped'})+'\n')
        self.assertEqual(audit.load_events(self.run)[1],'legacy_metadata_only')

    def test_wrong_run_and_duplicate_rejected(self):
        self.call(lambda *a,**k:self.response())
        lines=self.path.read_text().splitlines()
        self.path.write_text('\n'.join(lines+[lines[-1]])+'\n')
        with self.assertRaises(ValueError):audit.load_events(self.run)
        data=json.loads(lines[0]);data['run_id']='wrong'
        self.path.write_text(json.dumps(data)+'\n')
        with self.assertRaises(ValueError):audit.load_events(self.run)

    def test_sync_repeat_and_conflict(self):
        self.call(lambda *a,**k:self.response(status=500))
        frames,_=audit.load_events(self.run)
        fs=FakeStore()
        feature=types.ModuleType('hsfs.feature');feature.Feature=lambda name,**kw:None
        sync=types.ModuleType('sync_retraining_snapshot');sync.read_with_retry=lambda q,n:q.read()
        with patch.dict(sys.modules,{'hsfs.feature':feature,'sync_retraining_snapshot':sync}):
            receipt=audit.sync(fs,frames,self.run.name,upload=True)
            self.assertTrue(all(r['status']=='verified' for r in receipt))
            audit.sync(fs,frames,self.run.name,upload=True)
            self.assertEqual(sum(g.writes for g in fs.groups.values()),2)
            group=fs.groups[audit.GROUPS['calls']]
            group.data.loc[0,'event_json']='changed'
            with self.assertRaises(ValueError):audit.sync(fs,frames,self.run.name,upload=True)

    def test_large_response_truncated_and_rejected(self):
        body='x'*70000
        self.call(lambda *a,**k:self.response(body))
        frames,_=audit.load_events(self.run)
        record=json.loads(frames['failures'].event_json.iloc[0])
        self.assertTrue(record['response_truncated'])
        self.assertEqual(len(record['response_body']),65536)

    def test_sync_write_failure_not_retried(self):
        self.call(lambda *a,**k:self.response())
        frames,_=audit.load_events(self.run)
        fs=FakeStore()
        feature=types.ModuleType('hsfs.feature');feature.Feature=lambda name,**kw:None
        sync=types.ModuleType('sync_retraining_snapshot');sync.read_with_retry=lambda q,n:q.read()
        attempts=[]
        def fail(group,frame,**kwargs):
            attempts.append(1)
            raise TimeoutError('ambiguous write')
        with patch.dict(sys.modules,{'hsfs.feature':feature,'sync_retraining_snapshot':sync}), patch.object(FakeGroup,'insert',fail):
            with self.assertRaises(TimeoutError):audit.sync(fs,frames,self.run.name,upload=True)
        self.assertEqual(len(attempts),1)

    def test_partial_remote_rejected(self):
        self.call(lambda *a,**k:self.response())
        frames,_=audit.load_events(self.run);frame=frames['calls']
        with self.assertRaises(ValueError):audit.verify(frame.iloc[:1],frame,True)


class FakeGroup:
    description=audit.DESCRIPTION
    online_enabled=False
    primary_key=['event_id']
    event_time='event_time'
    version=1
    def __init__(self,name):self.name=name;self.writes=0;self.data=pd.DataFrame(columns=audit.COLUMNS)
    def __getitem__(self,key):return key
    def select_all(self):return self
    def filter(self,condition):return self
    def read(self):return self.data.copy()
    def insert(self,frame,**kwargs):
        self.writes+=1
        self.data = frame.copy().reset_index(drop=True) if self.data.empty else pd.concat([self.data,frame],ignore_index=True)


class FakeStore:
    def __init__(self):self.groups={}
    def get_feature_groups(self):return list(self.groups.values())
    def create_feature_group(self,**kwargs):
        group=FakeGroup(kwargs['name']);self.groups[group.name]=group;return group
    def get_feature_group(self,name,version):return self.groups[name]


if __name__=='__main__':unittest.main(verbosity=2)

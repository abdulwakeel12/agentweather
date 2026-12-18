import json
import unittest
from datetime import timedelta
from tests import test_forecast_ledger as base
from src.agentweather.storage.forecast_ledger import build_ledger, verify_rows, METRICS
from deployment.forecast_window import EXTENDED, METHOD


class DisplayTests(unittest.TestCase):
    def setUp(self):
        self.fx = base.LedgerTests()
        self.addCleanup(self.fx.doCleanups)
        self.fx.setUp()
        self.run = self.fx.run
        self.original = build_ledger(self.run)
        self.path = self.run/'execution_log.json'
        self.meta = self.run/'report_metadata.json'

    def setup_window(self, method):
        origin = self.fx.origin
        at = lambda h: (origin + timedelta(hours=h)).isoformat()
        tail = [dict(valid_time_utc=at(h), wind_direction_vector_valid=True,
                     **dict.fromkeys(METRICS,0.5)) for h in [25,26]]
        window = dict(start=at(3),end=at(26),origin=at(0),method=method,tail=tail)
        log = json.loads(self.path.read_bytes())
        log.update(display_interval_endpoints_utc=[at(3),at(26)],display_extension_method=method,
                   display_extended_hours=2 if method==EXTENDED else 0,
                   display_extra_estimates=2 if method==METHOD else 0)
        self.path.write_text(json.dumps(log))
        self.meta.write_text(json.dumps(dict(agent_run_id=self.run.name,future_window=window)))

    def test_direct_and_replay(self):
        self.setup_window(EXTENDED)
        frame = build_ledger(self.run)
        self.assertEqual(len(frame),592)
        original = frame[frame.method!='display_extension']
        self.assertEqual(set(original.record_id),set(self.original.record_id))
        self.assertEqual(len(verify_rows(original,frame,complete=False)),16)
        self.assertTrue(verify_rows(frame,frame).empty)
        shown = frame[frame.method.isin(['selected_models','display_extension']) & frame.prospective_interval]
        self.assertEqual(len(shown),192)
        self.assertEqual(shown.target_utc.nunique(),24)

    def test_fallback(self):
        self.setup_window(METHOD)
        frame = build_ledger(self.run)
        self.assertEqual((frame.model_name==METHOD).sum(),16)

    def test_wrong_target(self):
        self.setup_window(EXTENDED)
        data = json.loads(self.meta.read_bytes())
        data['future_window']['tail'].reverse()
        self.meta.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            build_ledger(self.run)

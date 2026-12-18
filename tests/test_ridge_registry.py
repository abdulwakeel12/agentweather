import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import ridge_registry as rr


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ctx = patch.multiple(rr, POINTER=self.root/'pointer.json', CACHE=self.root/'cached.json')
        ctx.start()
        self.addCleanup(ctx.stop)
        self.store = Mock()
        self.model = self.store.python.create_model.return_value
        self.model.version = 2
        self.store.get_model.return_value = self.model
        self.model.download.return_value = str(self.root)
        self.binary = self.root/'ridge_overlay.json'
        self.model.save.side_effect = lambda p: self.binary.write_bytes((Path(p)/self.binary.name).read_bytes())

    def test_verified_version_and_restore(self):
        ref = rr.publish(self.store, None, {'us_aqi':{'test':1}}, {})
        self.assertEqual(rr.pointer(),ref)
        with patch.object(rr,'registry',return_value=self.store):
            rr.restore()
        self.assertEqual(rr.active(),{'us_aqi':{'test':1}})
        rr.CACHE.write_bytes(b'corrupt')
        with self.assertRaises(ValueError):
            rr.active()

    def test_failed_upload_retains_previous(self):
        rr.POINTER.write_text('{"version":1}')
        self.model.save.side_effect = RuntimeError('offline')
        with self.assertRaises(RuntimeError):
            rr.publish(self.store,rr.pointer(),{'us_aqi':{}},{})
        self.assertEqual(rr.pointer(),{'version':1})

    def test_corrupt_download_never_activates(self):
        self.model.save.side_effect = lambda p:self.binary.write_bytes(b'bad')
        with self.assertRaises(ValueError):
            rr.publish(self.store,None,{'wind_speed_ms':{}},{})
        self.assertIsNone(rr.pointer())

    def test_stale_selection(self):
        rr.POINTER.write_text('{"version":3}')
        with self.assertRaises(ValueError):
            rr.publish(self.store,None,{'us_aqi':{}},{})
        self.model.save.assert_not_called()

    def test_numeric_parity(self):
        rng = np.random.default_rng(5)
        x = pd.DataFrame(rng.normal(size=(168,147)),columns=[str(i) for i in range(147)])
        pipe = Pipeline([('scaler',StandardScaler()),('ridge',Ridge(alpha=1.,solver='svd'))])
        pipe.fit(x,rng.normal(size=(168,24)))
        data = dict(feature_columns=list(x),target_columns=[f'us_aqi_t_plus_{i}h' for i in range(1,25)],
                    selected_alpha_by_metric={'us_aqi':1},pipelines_by_alpha={1:pipe})
        params = json.loads(rr.encoded(rr.export(data,'us_aqi')))
        np.testing.assert_allclose(rr.predict(params,x), np.maximum(pipe.predict(x),0), atol=1e-8)
        frame = pd.DataFrame(dict(horizon_hours=range(1,25),wind_speed_ms=7))
        updated = rr.overlay(frame,x.iloc[:1],{'us_aqi':params})
        self.assertTrue(updated.wind_speed_ms.eq(7).all())
        self.assertTrue(updated.us_aqi_model.eq('ridge').all())

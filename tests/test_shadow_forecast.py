import csv
import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from src.agentweather.models import shadow as sh


class ShadowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run = self.root/"42/data/experimental_forecasts/demo"
        self.run.mkdir(parents=True)
        self.o = datetime(2026,12,16,tzinfo=UTC)
        self.g = self.o + timedelta(minutes=87)
        self.log = dict(run_id="demo", status="success", generated_at_utc=self.g.isoformat(),
                        input_cutoff_utc=self.o.isoformat())
        (self.run/"execution_log.json").write_text(json.dumps(self.log))
        self.raw, self.base = [], []
        for h in range(1,25):
            t = self.o+h*sh.H
            row = dict(prediction_time_utc=self.o.isoformat(), valid_time_utc=t.isoformat(),
                       uv_index=4, temperature_c=25, wind_speed_ms=6)
            self.raw.append(dict(row,generated_at_utc=self.g.isoformat(),
                                 **{m+"_model":v for m,v in sh.MODELS.items()}))
            for label,source in [('persistence',self.o),('previous_day',t-24*sh.H)]:
                self.base.append(dict(row,baseline=label,baseline_source_time_utc=source.isoformat(),
                                      uv_index=2,wind_speed_ms=2))
        self.write(self.run/"forecast.csv", self.raw)
        self.write(self.run/"baseline_predictions.csv", self.base)

    @staticmethod
    def write(path, rows):
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

    def setup_score(self):
        data = sh.build(self.run,self.g)
        (self.run/sh.NAME).write_text(json.dumps(data))
        self.folder = self.run/"evaluations/check"
        self.folder.mkdir(parents=True)
        (self.folder/"evaluation_metadata.json").write_text(json.dumps(
            dict(checked_at_utc=(self.o+72*sh.H).isoformat())))
        rows = [dict(metric=r["metric"], valid_time_utc=r["target"], method="selected_models",
                     scored=r["metric"]!="temperature_c", reference=3,
                     prediction=r["values"]["selected_models"]) for r in data["forecasts"]]
        self.write(self.folder/"comparison_by_target.csv",rows)
        return data,rows

    def test_future_only(self):
        f = sh.build(self.run,self.g)["forecasts"]
        self.assertEqual(len(f),66)
        self.assertEqual(sh.timestamp(f[0]["target"]),self.o+3*sh.H)

    def test_hour_boundary(self):
        f = sh.build(self.run,self.o+2*sh.H+timedelta(seconds=1))["forecasts"]
        self.assertEqual(len(f),63)

    def test_candidates(self):
        f = sh.build(self.run,self.g)["forecasts"]
        self.assertEqual(f[0]["values"]["uv_blend"],2.5)
        self.assertEqual(f[2]["values"]["quarter_lstm"],3)
        self.assertAlmostEqual(f[1]["values"]["morning"],23.84250425)

    def test_wrong_baseline(self):
        self.base[1]["baseline_source_time_utc"] = self.o.isoformat()
        self.write(self.run/"baseline_predictions.csv",self.base)
        with self.assertRaises(ValueError):
            sh.build(self.run,self.g)

    def test_partial_references_and_scores(self):
        self.setup_score()
        sh.score(self.root)
        result = json.loads((self.folder/"shadow_scores_v1.json").read_bytes())
        scores = {r["method"]:r for r in result["scores"]}
        self.assertNotIn("morning",scores)
        self.assertEqual(scores["uv_blend"]["n"],22)
        self.assertEqual(scores["uv_blend"]["rmse"],.5)

    def test_tampering(self):
        data,_ = self.setup_score()
        data["forecasts"][0]["values"]["uv_blend"] = 10
        (self.run/sh.NAME).write_text(json.dumps(data))
        with self.assertRaises(SystemExit):
            sh.score(self.root)
        self.assertFalse((self.folder/"shadow_scores_v1.json").exists())

    def test_old_artifacts(self):
        self.setup_score()
        (self.run/sh.NAME).unlink()
        sh.score(self.root)
        self.assertFalse((self.folder/"shadow_scores_v1.json").exists())

    def test_creation_does_not_modify_sources(self):
        before = {p:p.read_bytes() for p in self.run.iterdir()}
        with patch.object(sh,"datetime",wraps=datetime) as clock:
            clock.now.return_value = self.g
            sh.generate(self.run.parent)
            with self.assertRaises(FileExistsError):
                sh.generate(self.run.parent)
        self.assertTrue(all(p.read_bytes()==v for p,v in before.items()))

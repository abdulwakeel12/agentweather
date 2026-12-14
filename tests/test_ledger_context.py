import hashlib
import importlib.util
import json
import os
import unittest
from unittest.mock import patch

import pandas as pd
from tests import test_forecast_ledger as fixtures
from src.agentweather.agents.ledger_context import previous_ledger, compare


class Handoff(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.LedgerTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.folder = fixture.run.parent
        self.run = self.folder / "experimental_forecasts" / fixture.run.name
        self.run.parent.mkdir()
        fixture.run.rename(self.run)
        self.origin = fixture.origin + pd.Timedelta(hours=1)
        self.manifest = self.folder / "publication.json"
        self.manifest.write_text(json.dumps(dict(run_id=self.run.name, files={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.run.iterdir()})))
        self.frame = pd.read_csv(self.run/"forecast.csv")
        self.frame["prediction_time_utc"] = self.origin
        self.frame["valid_time_utc"] = pd.date_range(self.origin, periods=25, freq="h")[1:]
        self.frame["temperature_c"] = 2.5
        self.frame.loc[23, "temperature_c"] = 50

    def test_overlap(self):
        prior = previous_ledger(self.folder, self.origin)
        self.assertEqual(len(prior["rows"]), 192)
        result = compare(prior, self.frame)
        self.assertEqual((result["hours"], result["temperature_c"], result["us_aqi"]), (23, 2, 0))
        self.assertNotIn("rows", result)

    def test_replay_and_gap(self):
        for offset, expected in [(-1,"not_earlier"), (-2,"not_earlier"), (23,"no_overlap")]:
            result = previous_ledger(self.folder, self.origin + pd.Timedelta(hours=offset))
            self.assertEqual(result, {"status": expected})

    def test_bad_checksum(self):
        (self.run/"forecast.csv").write_text("changed")
        self.assertEqual(previous_ledger(self.folder, self.origin), {"status":"invalid_publication"})

    def test_first_run(self):
        self.manifest.unlink()
        self.assertEqual(previous_ledger(self.folder, self.origin), {"status":"first_run"})

    @unittest.skipUnless(importlib.util.find_spec("langgraph"), "requires langgraph")
    def test_graph(self):
        from src.agentweather.agents.experimental_agents import run_agents
        out = self.folder / "new"
        out.mkdir()
        with patch.dict(os.environ, {"AGENTWEATHER_GROQ_ENABLED":"false"}), patch(
            "src.agentweather.agents.experimental_agents.assess_drift", return_value=dict(
                quality_passed=True, flagged_metrics=[], limitations=[], status="passed")):
            _, _, events = run_agents(pd.DataFrame(), self.origin, lambda: self.frame,
                                      out, "new", publication_dir=self.folder)
        self.assertEqual(len(events), 4)
        self.assertIn("23 matching hours", (out/"report.md").read_text(encoding="utf-8"))
        state = json.loads((out/"alert_policy.json").read_bytes())["ledger_comparison"]
        self.assertEqual(state["run_id"], self.run.name)

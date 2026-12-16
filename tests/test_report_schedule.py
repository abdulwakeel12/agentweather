import unittest
from src.agentweather.agents.report_schedule import decide, schedule

NOW = "2026-12-15T19:00:00Z"
DAY = "2026-12-16"
A = dict(label="Heat", start=NOW, end="2026-12-15T22:00:00Z", severity="Review")


class ScheduleTests(unittest.TestCase):
    def test_midnight(self):
        self.assertEqual(decide(NOW, [], [], "2026-12-15")["reasons"], ["daily"])

    def test_overlap(self):
        self.assertFalse(decide(NOW, [dict(A, start=A["end"])], [A], DAY)["reasons"])

    def test_new(self):
        self.assertEqual(decide(NOW, [A], [], DAY)["new_conditions"], ["Heat"])

    def test_separate_window(self):
        later = dict(A, start="2026-12-16T01:00:00Z", end="2026-12-16T02:00:00Z")
        self.assertTrue(decide(NOW, [later], [A], DAY)["reasons"])

    def test_escalation(self):
        elevated = dict(A, severity="Elevated")
        self.assertTrue(decide(NOW, [elevated], [A], DAY)["reasons"])
        self.assertFalse(decide(NOW, [A], [elevated], DAY)["reasons"])

    def test_recovery(self):
        self.assertEqual(schedule(".", {"status": "first_run"}, {}, NOW)["reasons"],
                         ["recovery_first_run"])

    def test_verified_and_corrupt_publication(self):
        import hashlib
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            run = folder / "experimental_forecasts" / "abc"
            run.mkdir(parents=True)
            file = run / "report_metadata.json"
            hazards = {"windows": [A]}
            file.write_text(json.dumps(dict(agent_run_id="abc", hazards=hazards)))
            files = {file.name: hashlib.sha256(file.read_bytes()).hexdigest()}
            (folder / "publication.json").write_text(json.dumps(
                dict(run_id="abc", files=files, generated_at_utc=NOW)))
            prior = dict(status="verified", run_id="abc")
            self.assertEqual(schedule(folder, prior, hazards, NOW)["reasons"], [])
            file.write_bytes(b"{}")
            self.assertEqual(schedule(folder, prior, hazards, NOW)["reasons"],
                             ["recovery_invalid_metadata"])

import unittest
from deployment.activity_summary import call_summary, drift_summary, timeline


class ActivityTests(unittest.TestCase):
    def test_midnight(self):
        event = dict(timestamp_utc="2026-12-15T19:01:00Z", node="report", message="Saved")
        row, = timeline(dict(agent_events=[event]))
        self.assertEqual(row["Time (PKT)"], "16 Dec 00:01:00")
        self.assertEqual(row["Agent"], "Weather report")

    def test_empty(self):
        self.assertEqual(timeline({}), [])
        self.assertEqual(drift_summary({})[0], "info")

    def test_no_invented_time(self):
        self.assertEqual(timeline({"agent_events": [{}]})[0]["Time (PKT)"], "Unavailable")

    def test_drift(self):
        data = dict(monitoring_status="no_screening_flags", flagged_metrics=[])
        self.assertEqual(drift_summary(data)[0], "success")
        data["flagged_metrics"].append("us_aqi")
        self.assertEqual(drift_summary(data)[0], "warning")

    def test_average(self):
        rows = [{"Status": "Succeeded", "Latency (ms)": 358},
                {"Status": "Failed", "Latency (ms)": 347}]
        self.assertEqual(call_summary(rows), (2, 1, "352.5 ms"))
        rows[1]["Latency (ms)"] = None
        self.assertEqual(call_summary(rows)[2], "—")

    def test_skipped(self):
        rows = [{"Status": k} for k in ["Skipped", "Configuration error"]]
        self.assertEqual(call_summary(rows), (0, 0, "—"))

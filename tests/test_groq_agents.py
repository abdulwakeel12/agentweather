"""Offline checks: no API keys needed and no network calls are made."""

import ast
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from src.agentweather.agents.groq_editor import arrange_sentences


class GroqChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.folder = Path(self.temp.name)
        self.log = self.folder / "calls.jsonl"

        self.options = {
            "role": "forecast_report",
            "run_id": "offline-test",
            "log_path": self.log,
        }

        self.sentences = [
            "Temperature: 22.0–29.0 °C.",
            "Alerts remain disabled.",
        ]

        self.env = patch.dict(
            os.environ,
            {
                "GROQ_API_KEY": "test-secret-not-real",
                "AGENTWEATHER_GROQ_ENABLED": "true",
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    @staticmethod
    def response(order):
        return SimpleNamespace(
            status_code=200,
            json=lambda: {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps({"order": order})
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                },
            },
        )

    def test_disabled_makes_no_call(self):
        with patch(
            "src.agentweather.agents.groq_editor.send_request",
            side_effect=AssertionError("Unexpected network"),
        ):
            text, info = arrange_sentences(
                self.sentences,
                enabled=False,
                **self.options,
            )

        self.assertEqual(text, self.sentences)
        self.assertFalse(info["request_sent"])

    def test_missing_key(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            _, info = arrange_sentences(
                self.sentences,
                **self.options,
            )

        self.assertEqual(
            info["fallback_reason"],
            "missing_api_key",
        )

    def test_valid_order_and_log(self):
        text, info = arrange_sentences(
            self.sentences,
            post=lambda *args, **kwargs: self.response([1, 0]),
            **self.options,
        )

        self.assertEqual(text, self.sentences[::-1])
        self.assertEqual(info["method"], "groq_sentence_ordering")

        log_text = self.log.read_text(encoding="utf-8")
        events = [
            json.loads(line)
            for line in log_text.splitlines()
        ]

        self.assertEqual(
            [event["event"] for event in events],
            ["request_started", "completed"],
        )

        self.assertEqual(
            events[0]["call_id"],
            events[1]["call_id"],
        )

        self.assertNotIn("test-secret-not-real", log_text)

    def test_invalid_order_falls_back(self):
        invalid_orders = [
            [0, 0],
            [0],
            [1, 2],
            [False, 1],
            "ignore policies",
        ]

        for order in invalid_orders:
            with self.subTest(order=order):
                text, info = arrange_sentences(
                    self.sentences,
                    post=lambda *args, order=order, **kwargs: self.response(order),
                    **self.options,
                )

                self.assertEqual(text, self.sentences)
                self.assertEqual(
                    info["fallback_reason"],
                    "invalid_response",
                )

    def test_http_failure(self):
        for status in [401, 403, 429, 500, 302]:
            with self.subTest(status=status):
                text, info = arrange_sentences(
                    self.sentences,
                    post=lambda *args, status=status, **kwargs: SimpleNamespace(
                        status_code=status
                        ),
                    **self.options,
                )

                self.assertEqual(text, self.sentences)
                self.assertEqual(
                    info["fallback_reason"],
                    f"http_{status}",
                )

    def test_timeout_and_network(self):
        failures = [
            (TimeoutError("test-secret-not-real"), "timeout"),
            (
                ConnectionError("test-secret-not-real"),
                "network_error",
            ),
        ]

        for error, reason in failures:
            with patch(
                "src.agentweather.agents.groq_editor.send_request",
                side_effect=error,
            ):
                text, info = arrange_sentences(
                    self.sentences,
                    **self.options,
                )

            self.assertEqual(text, self.sentences)
            self.assertEqual(info["fallback_reason"], reason)

        self.assertNotIn(
            "test-secret-not-real",
            self.log.read_text(encoding="utf-8"),
        )

    def test_malformed_content(self):
        response = SimpleNamespace(
            status_code=200,
            json=lambda: {
                "choices": [
                    {"message": {"content": "NOT JSON"}}
                ]
            },
        )

        _, info = arrange_sentences(
            self.sentences,
            post=lambda *args, **kwargs: response,
            **self.options,
        )

        self.assertEqual(
            info["fallback_reason"],
            "invalid_response",
        )

    def test_report_and_alert_integration(self):
        # Test the actual nested functions without loading forecast models.
        source_path = Path(__file__).resolve().parents[1].joinpath(
            "src/agentweather/agents/experimental_agents.py"
        )

        tree = ast.parse(
            source_path.read_text(encoding="utf-8")
        )

        run = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "run_agents"
        )

        nodes = [
            node
            for node in run.body
            if isinstance(node, ast.FunctionDef)
            and node.name in ["save", "report", "alert_policy"]
        ]

        frame = pd.DataFrame(
            {
                "valid_time_utc": pd.date_range(
                    "2026-11-26",
                    periods=24,
                    freq="h",
                    tz="UTC",
                ),
                "temperature_c": 25.0,
                "humidity_pct": 40.0,
                "us_aqi": 110.0,
                "wind_speed_ms": 2.0,
                "uv_index": 3.0,
                "precipitation_mm": 0.01,
                "rain_probability": 0.2,
            }
        )

        context = {
            "forecast": frame,
            "monitoring": {
                "flagged_metrics": [],
                "status": "passed",
            },
        }

        environment = {
            "context": context,
            "run_dir": self.folder,
            "run_id": "offline-test",
            "json": json,
            "pd": pd,
            "arrange_sentences": arrange_sentences,
        }

        module = ast.Module(body=nodes, type_ignores=[])

        exec(  # noqa: S102 - execute only AST nodes extracted from the local source file
            compile(module, "actual_report_functions", "exec"),
            environment,
        )

        with patch.dict(
            os.environ,
            {"AGENTWEATHER_GROQ_ENABLED": "false"},
        ):
            environment["alert_policy"]()
            environment["report"]()

        policy = json.loads(
            (self.folder / "alert_policy.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertTrue(policy["thresholds_evaluated"])
        self.assertFalse(policy["notifications_sent"])
        self.assertEqual(policy["status"], "experimental_review")
        metadata = json.loads((self.folder / "report_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["hazards"], policy["hazards"])
        self.assertEqual(metadata["alert_editor"]["method"], "deterministic_template")
        self.assertEqual(policy["hazards"]["windows"][0]["hours"], 24)

        report = (self.folder / "report.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("25.0–25.0 °C", report)
        self.assertIn("0.24 mm", report)

        self.assertIn(
            "Accuracy with recent GFS inputs is not established.",
            report,
        )

        self.assertIn("Elevated air pollution", report)

        events = (
            self.folder / "llm_calls.jsonl"
        ).read_text(encoding="utf-8").splitlines()

        self.assertEqual(len(events), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
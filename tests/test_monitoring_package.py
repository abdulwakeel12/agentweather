import importlib
import subprocess
import sys
import unittest

from src.agentweather.data.paths import PROJECT_ROOT


class MonitoringTests(unittest.TestCase):
    def test_command_help(self):
        for name in ("drift_log", "drift_decision", "manual_drift_sync", "notify_drift"):
            with self.subTest(name=name):
                result = subprocess.run(
                    [sys.executable, name + ".py", "--help"], cwd=PROJECT_ROOT,
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--help", result.stdout)

    def test_entry_points(self):
        for name in ("drift_agent", "drift_log", "drift_decision",
                     "manual_drift_sync", "notify_drift"):
            with self.subTest(name=name):
                impl = importlib.import_module("src.agentweather.monitoring." + name)
                self.assertIs(importlib.import_module(name).main, impl.main)
                if name == "drift_agent":
                    self.assertEqual(impl.BASE_DIR, PROJECT_ROOT)

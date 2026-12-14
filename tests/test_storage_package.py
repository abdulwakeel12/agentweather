import ast
import subprocess
import sys
import unittest

from src.agentweather.data.paths import PROJECT_ROOT


class StorageTests(unittest.TestCase):
    def test_offline_help(self):
        for name in ("forecast_ledger", "sync_agent_logs", "upload_air_quality"):
            with self.subTest(name=name):
                p = subprocess.run([sys.executable, name + ".py", "--help"],
                                   cwd=PROJECT_ROOT, capture_output=True, timeout=45)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertIn(b"--help", p.stdout)

    def test_uploader_paths_without_execution(self):
        for name in ("upload_air_quality", "upload_weather"):
            with self.subTest(name=name):
                path = PROJECT_ROOT / "src/agentweather/storage" / (name + ".py")
                tree = ast.parse(path.read_text(encoding="utf-8"))
                self.assertTrue(any(isinstance(n, ast.ImportFrom)
                                    and n.module == "src.agentweather.data.paths"
                                    and n.names[0].name == "PROJECT_ROOT"
                                    and n.names[0].asname == "BASE_DIR" for n in tree.body))
                wrapper = (PROJECT_ROOT / (name + ".py")).read_text(encoding="utf-8")
                self.assertIn("from src.agentweather.storage." + name + " import", wrapper)

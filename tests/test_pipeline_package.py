import runpy
import sys
import types
import unittest
from unittest.mock import Mock, patch

from src.agentweather.data.paths import PROJECT_ROOT
from src.agentweather.pipelines import run_pipeline as job


class PipelineTests(unittest.TestCase):
    def test_entry_points(self):
        for name in ("run_pipeline", "agent_workflow", "run_experimental_pipeline",
                     "run_daily_retraining"):
            with self.subTest(name=name):
                key = "src.agentweather.pipelines." + name
                fake = types.ModuleType(key)
                fake.main = Mock(return_value=7)
                with patch.dict(sys.modules, {key: fake}):
                    path = str(PROJECT_ROOT / (name + ".py"))
                    if name == "run_daily_retraining":
                        runpy.run_path(path, run_name="__main__")
                    else:
                        with self.assertRaises(SystemExit) as exc:
                            runpy.run_path(path, run_name="__main__")
                        self.assertEqual(exc.exception.code, 7)
                    fake.main.assert_called_once_with()

    def test_collection_commands(self):
        self.assertEqual(job.BASE_DIR, PROJECT_ROOT)
        with patch.object(job.subprocess, "run") as launch:
            launch.return_value.returncode = 0
            self.assertEqual(job.main(), 0)
            expected = ["main.py", "check_air_quality.py", "build_hourly_dataset.py"]
            self.assertEqual([c.args[0][-1] for c in launch.call_args_list],
                             [str(PROJECT_ROOT / f) for f in expected])
            self.assertTrue(all(c.kwargs["cwd"] == PROJECT_ROOT for c in launch.call_args_list))
            launch.reset_mock()
            launch.return_value.returncode = 1
            self.assertEqual(job.main(), 1)
            launch.assert_called_once()

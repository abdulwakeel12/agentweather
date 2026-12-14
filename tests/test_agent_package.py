import ast
import unittest
from pathlib import Path
from unittest.mock import patch

from src.agentweather.agents import groq_editor
from src.agentweather.data.paths import PROJECT_ROOT


class AgentPackageTests(unittest.TestCase):
    def test_publication_path(self):
        path = PROJECT_ROOT / "src/agentweather/agents/experimental_agents.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        run = next(n for n in tree.body if getattr(n, "name", "") == "run_agents")
        assignment = next(n for n in run.body if isinstance(n, ast.Assign)
                          and ast.unparse(n.targets[0]) == "folder")
        self.assertEqual(ast.unparse(assignment.value),
                         "publication_dir or PROJECT_ROOT / 'deployment/cloud_data'")
        self.assertEqual(PROJECT_ROOT, Path(__file__).resolve().parents[1])

    def test_groq_patch_target(self):
        with patch("src.agentweather.agents.groq_editor.send_request") as mock:
            self.assertIs(groq_editor.arrange_sentences.__globals__["send_request"], mock)

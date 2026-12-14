import ast
import unittest
from pathlib import Path
from importlib.util import find_spec

from src.agentweather.data.paths import PROJECT_ROOT


class ModelPackageTests(unittest.TestCase):
    names = "train_lstm train_rain_probability train_wind_direction compare_models".split()

    def test_module_commands(self):
        for name in self.names:
            with self.subTest(name=name):
                spec = find_spec("src.agentweather.models." + name)
                self.assertIsNotNone(spec)
                tree = ast.parse(Path(spec.origin).read_text(encoding="utf-8"))
                self.assertTrue(any(isinstance(node, ast.If) and
                                    ast.unparse(node.test) == "__name__ == '__main__'"
                                    for node in tree.body))

    def test_output_root(self):
        self.assertEqual(PROJECT_ROOT, Path(__file__).resolve().parents[1])
        for name in self.names:
            with self.subTest(name=name):
                path = PROJECT_ROOT / "src/agentweather/models" / (name + ".py")
                tree = ast.parse(path.read_text(encoding="utf-8"))
                env = {"__package__": "src.agentweather.models"}
                nodes = [node for node in tree.body if isinstance(node, ast.ImportFrom)
                         and node.module == "data.paths" and node.level == 2]
                nodes += [node for node in tree.body if isinstance(node, ast.Assign)
                          and ast.unparse(node.targets[0]) == "BASE_DIR"]
                exec(compile(ast.Module(nodes, []), str(path), "exec"), env)
                self.assertEqual(env["BASE_DIR"], PROJECT_ROOT)

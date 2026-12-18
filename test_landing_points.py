"""Load just the parser. Importing the historic updater starts network I/O."""
import ast
from pathlib import Path
import unittest

source = Path(__file__).with_name("update_internet.py")
module = ast.parse(source.read_text(encoding="utf-8"))
function = next(node for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "point")
namespace = {}
exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), namespace)
point = namespace["point"]


class LandingTests(unittest.TestCase):
    def test_zero_and_missing(self):
        self.assertEqual(point({"properties": {"cables": 0}})["cables"], 0)
        self.assertIsNone(point({"properties": {}})["cables"])
        self.assertEqual(point({"properties": {"cable_count": 5}})["cables"], 5)

    def test_empty_list_is_explicit(self):
        item = {"geometry": {"coordinates": [0, 45]},
                "properties": {"cables": [], "cable_count": 2}}
        result = point(item)
        self.assertEqual(result["cables"], [])
        self.assertEqual((result["lon"], result["lat"]), (0, 45))


if __name__ == "__main__":
    unittest.main()

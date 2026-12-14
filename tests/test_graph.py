import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from repository import Review


class GraphTests(unittest.TestCase):
    def setUp(self):
        base = "from .lib import work as run\ndef main():\n    return 0\n"
        files = {"src/pkg/job.py": base, "src/pkg/lib.py":
                 "from typing import overload\n@overload\ndef work(): ...\ndef work(): return 1\n"}
        self.review = Review(files, "src/pkg/job.py", [base, base.replace("0", "run()"),
                             base.replace("main()", "main(run)").replace("0", "run()")])

    def test_cross_file(self):
        call = self.review.call
        self.assertEqual(call("get_dependencies", "A", path="src/pkg/job.py"), ["pkg.lib.work"])
        self.assertEqual(call("get_callees", "A", symbol="pkg.job.main"), [["pkg.lib.work", 3]])
        self.assertEqual(call("get_callers", "A", symbol="pkg.lib.work"), [["pkg.job.main", 3]])
        self.assertEqual(call("get_function_source", "A", symbol="pkg.lib.work")["start"], 4)
        for version in ("base", "B"):
            self.assertFalse(call("get_callees", version, symbol="pkg.job.main"))
        self.assertEqual(self.review.graphs["B"].unknown["pkg.job.main"], [["run", 3]])

    def test_routing(self):
        self.assertIn("delta", self.review.get_quality_metrics())
        with self.assertRaises(KeyError):
            self.review.call("get_quality_metrics", "A")
        self.assertEqual(self.review.call("get_changed_blocks", "A")[0]["after"], [2, 3])
        self.assertEqual(self.review.call("get_changed_blocks", "base"), [])

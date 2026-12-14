import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from benchmark import BUNDLE, load_benchmark
from pairs import apply_patch, inspect_patch, safe_path, structure
from prepare import MANIFEST, match, review_flags
from report import layout, replay
from analysis import compare, inspect_module
from prompts import issue_for


DIFF = """diff --git a/mod.py b/mod.py
--- a/mod.py
+++ b/mod.py
@@ -1,2 +1,2 @@
 def value():
-    return 1
+    return 2
"""


class SelectionTests(unittest.TestCase):
    def test_graph_and_nested_counts(self):
        graph = inspect_module("""class Queue:
    def choose(self):
        def inner():
            if ready:
                return 1
        return inner()
    async def pop(self):
        other.choose()
        return self.choose()
""")
        self.assertIn(["Queue.pop", "Queue.choose", 9], graph["edges"])
        self.assertIn(["Queue.choose", "Queue.choose.inner", 6], graph["edges"])
        self.assertEqual(graph["unresolved"], [["Queue.pop", 8]])
        self.assertEqual(graph["metrics"]["cc"], 4)
        self.assertEqual(graph["metrics"]["cognitive"], 1)
        self.assertEqual(graph["metrics"]["nesting"], 1)

    def test_metric_symmetry(self):
        a = "def f(x): return x"
        b = "def f(x):\n    if x: return x\n    return 0"
        self.assertEqual(compare([a, a, b])["preference"], "A")
        self.assertEqual(compare([a, b, a])["preference"], "B")
        self.assertEqual(compare([a, b, b])["preference"], "Denk")

    def test_separate_copies(self):
        name, changes, files = inspect_patch(DIFF)
        self.assertEqual((name, len(changes), files), ("mod.py", 2, ("mod.py",)))
        original = b"def value():\n    return 1\n"
        for number in ("2", "3"):
            result = apply_patch(DIFF.replace("return 2", "return " + number),
                                 {name: original}, name)
            self.assertEqual(result, original.replace(b"1", number.encode()))
        with self.assertRaises(ValueError):
            apply_patch(DIFF, {name: b"different\n"}, name)

    def test_invalid_inputs(self):
        for path in ("../x.py", ".git/config", "/file.py", r"C:\file.py", "dir/../../x"):
            self.assertFalse(safe_path(path))
        for diff in (DIFF.replace("mod.py", "../x.py"), DIFF.replace("mod.py", "tests/test_x.py"),
                     DIFF + DIFF.replace("mod.py", "mod2.py")):
            with self.assertRaises(ValueError):
                inspect_patch(diff)
        self.assertEqual(inspect_patch(DIFF + DIFF.replace("mod.py", "tests/x.py"))[0], "mod.py")

    def test_ignore_only_cosmetic_differences(self):
        code = b"def f():\n    return 5"
        other = b"def f():\n    'doc'\n    return 5  # comment\n"
        self.assertEqual(structure(code), structure(other))
        self.assertNotEqual(structure(code), structure(code.replace(b"5", b"6")))
        with self.assertRaises(SyntaxError):
            structure(b"def f()")

    def test_matching_is_maximal_and_reproducible(self):
        edges = {"one": ["a", "b"], "two": ["a"], "three": ["b", "c"]}
        self.assertEqual(match(edges), {"one": "b", "two": "a", "three": "c"})
        self.assertEqual(match(edges), match(dict(reversed(list(edges.items())))))
        self.assertEqual(len(match({"one": ["a"], "two": ["a"]})), 1)

    def test_review_before_blinding(self):
        self.assertEqual(review_flags("Task\nProposed solution\n@@ -1,1 +1,2 @@"),
                         ["inline_diff", "solution_hint"])
        self.assertFalse(review_flags("Use a round robin queue."))

    def test_display_does_not_lose_or_reorder_lines(self):
        inputs = (["x", "y", "z"], ["y", "y", "z", "tail"], ["top", "x", "z"])
        rows = list(layout(*inputs))
        for side, text in enumerate(inputs):
            self.assertEqual([r[side] for r in rows if r[side] is not None], list(range(len(text))))

    @unittest.skipUnless(MANIFEST.exists() and BUNDLE.exists(), "requires local sample")
    def test_all_pairs_replay_offline(self):
        sample = json.loads(MANIFEST.read_text(encoding="utf-8"))["matches"]
        self.assertEqual(sum(p["id"].startswith("S") for p in sample), 50)
        self.assertEqual(sum(p["id"].startswith("P") for p in sample), 5)
        self.assertEqual(len({p["task"] for p in sample}), len(sample))
        self.assertEqual(len({(p["repo"], p["path"]) for p in sample}), len(sample))
        tasks = load_benchmark()
        with patch("pairs.download", side_effect=AssertionError("uncached file")):
            for pair in sample:
                with self.subTest(case=pair["id"]):
                    self.assertFalse(review_flags(issue_for(pair, tasks[pair["task"]])))
                    a, b = pair["candidates"]
                    self.assertNotEqual(a["canonical_model"], b["canonical_model"])
                    for item in (a, b):
                        self.assertNotEqual(item["company"].lower(), "openai")
                    pages = replay(pair, tasks[pair["task"]])
                    self.assertEqual(len({structure(p.encode("utf-8")) for p in pages}), 3)


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from context_audit import excerpts


class ExcerptTests(unittest.TestCase):
    def test_union_and_line_numbers(self):
        rows = excerpts({"base": "a\nb\nc\nd\ne\nf\ng\nh",
                         "A": "a\nx\nb\nc\nd\ne\nf\ng\nh",
                         "B": "a\nb\nc\nd\ne\nf\nh"}, 1)
        self.assertEqual(rows["base"], "1 a\n2 b\n6 f\n7 g\n8 h")
        self.assertEqual(rows["A"], "1 a\n2 x\n3 b\n7 f\n8 g\n9 h")
        self.assertEqual(rows["B"], "1 a\n2 b\n6 f\n7 h")

    def test_replacement_and_eof(self):
        rows = excerpts({"base": "a\nb", "A": "c\nd", "B": "a\nb\nz"}, 1)
        self.assertEqual(rows, {"base": "1 a\n2 b", "A": "1 c\n2 d", "B": "1 a\n2 b\n3 z"})

import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pilot_summary import PROMPTS, TASKS, summarize


def sample():
    return [dict(id=t, prompt=p, policy="example", radius=15,
                 methods={"M2":"A","M4":"B"}, escalated=True,
                 total_ms=1200, api_calls=2, investigator=dict(trace=[dict(tool="get_callers")],
                 usage=[dict(input_tokens=100,total_tokens=150)]),
                 reviewer=dict(usage=[dict(input_tokens=50,total_tokens=60)]))
            for t in TASKS for p in PROMPTS]


class PilotSummaryTests(unittest.TestCase):
    def test_missing_response_is_not_a_tie(self):
        rows = sample()
        rows[0]["methods"]["M4"] = None
        rows[0]["role_errors"] = {"investigator":"Evidence mismatch"}
        rows[0]["investigator"]["usage"] = [None]
        summary = summarize(rows, 2.69)
        self.assertEqual(summary["valid"],9)
        self.assertEqual(summary["valid_m4"],9)
        self.assertEqual(summary["changed"],9)
        self.assertEqual(summary["prompt_pairs"],4)
        self.assertEqual(summary["prompt_matches"],4)
        self.assertEqual(summary["known_calls"],19)
        self.assertEqual(summary["calls"],20)
        self.assertEqual(summary["known_tokens"],1950)

    def test_missing_or_duplicate_task(self):
        rows = sample()
        with self.assertRaises(ValueError):
            summarize(rows[:-1],2.69)
        with self.assertRaises(ValueError):
            summarize(rows+[rows[0]],2.69)

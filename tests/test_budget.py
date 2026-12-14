import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from budget import estimate
from chat_policy import ChatPolicy, PROMPTS


class BudgetTests(unittest.TestCase):
    def test_long_threshold_per_turn(self):
        r = estimate([272000],[1],calls=0,fraction=0,repeats=1,decision=1000,request=150)
        self.assertEqual(r["long_requests"],1)
        self.assertEqual(r["standard_usd"]["gpt-6-luna"],
                         round(((272000+2*272001)*.1+2500*.5)/1e6,4))

    def test_repetition_and_m6(self):
        r = estimate([100]*100,[0,5,10],calls=2,fraction=.5,repeats=3,decision=1000,request=150)
        self.assertEqual((r["roles"],r["requests"],r["output_tokens"]),(750,1350,840000))
        self.assertEqual(r["input_tokens"],135000+300*15)

    def test_only_instruction_changes(self):
        pairs = [ChatPolicy(None,p).messages(role="investigator",issue="Task",path="m.py",
                 sources={"base":"def f(): pass"},history=[]) for p in PROMPTS]
        self.assertEqual(len(pairs),2)
        self.assertNotEqual(pairs[0][0],pairs[1][0])
        self.assertEqual(pairs[0][1],pairs[1][1])

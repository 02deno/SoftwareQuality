import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main_analysis import references
from ordinal_analysis import analyze_ordinal,ordinal_alpha,tau_b,tau_interval


def participant(person,flip,choice,x,y):
    item = dict(task="S01",flip=flip,shown=dict(choice=choice,clarity=x,change=y))
    return dict(batch="main",pool="S",person=person,payload=dict(consent=True,records=[item]))


class OrdinalTests(unittest.TestCase):
    def test_flip_and_missing_per_field(self):
        a = participant(1,False,"?","-2","?")
        b = participant(2,True,"B","2","1")
        gold,summary,scores = references([a,b],"main")
        self.assertEqual(gold,{})
        self.assertEqual(scores["clarity"]["S01"],[-2,-2])
        self.assertEqual(scores["change"]["S01"],[-1])
        self.assertEqual(summary["ordinal"]["clarity"]["raw_agreement"],1)
        self.assertEqual(summary["ordinal"]["change"]["paired_tasks"],0)
        with self.assertRaises(ValueError):
            references([a,a],"main")
        with self.assertRaises(ValueError):
            references([participant(3,False,"A","3","1")],"main")

    def test_alpha_midrank_distance(self):
        self.assertAlmostEqual(ordinal_alpha([[0,0],[1,2],[-2]]),5/6)
        self.assertEqual(ordinal_alpha([[-1,-1,-1],[2,2]]),1)
        self.assertIsNone(ordinal_alpha([[1,1],[2]]))
        self.assertAlmostEqual(ordinal_alpha([[0,1],[1,0]]),-0.5)

    def test_ties_and_degenerate_groups(self):
        points = [(1,1),(1,2),(2,2)]
        self.assertAlmostEqual(tau_b(points),0.5)
        self.assertEqual(tau_b([(0,2),(1,1),(2,0)]),-1)
        self.assertIsNone(tau_b([(1,1),(1,2)]))
        self.assertIsNone(tau_interval(points,["a"]*3,50)["ci95"])
        result = tau_interval([(1,1),(2,2),(3,3)],["a","a","b"],100)
        self.assertEqual(result["ci95"],[1,1])
        self.assertTrue(0<result["valid_draws"]<100)

    def test_selected_roles_and_complete_tasks(self):
        def role(n):
            return dict(decision=dict(clarity=n,change=-n))
        rows = [dict(id=t,repo=t,reviewer=role(v),investigator=role(-v),
                     escalated=True,no_tools=role(v)) for t,v in [("x",-1),("y",1),("z",2)]
                for _ in range(6)]
        rows[-1]["investigator"] = dict(decision=None)
        scores = {k:{"x":[-1,-1],"y":[1,1],"z":[2,2]} for k in ("clarity","change")}
        result = analyze_ordinal(rows,scores,dict(prompts=[1,2],seeds=[1,2,3],bootstrap=50))
        self.assertEqual(result["M4"]["clarity"]["matched_tasks"],2)
        self.assertEqual(result["M4"]["clarity"]["model_task_medians"],{"-1.0":1,"1.0":1})
        self.assertEqual(result["M4"]["clarity"]["tau_b"],-1)
        self.assertEqual(result["M3"]["change"]["tau_b"],1)
        self.assertEqual(result["M6"]["clarity"]["tau_b"],1)
        self.assertEqual(result["M2"]["change"]["tau_b"],-1)
        json.dumps(result,allow_nan=False)

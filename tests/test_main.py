import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from io import BytesIO
from urllib.error import HTTPError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main_analysis import consensus,analyze,route_outcomes,check_settings
from main_run import run,unit,PLAN
from model_pilot import LocalChat
from repository import Review


def tiny():
    texts = ["def f():\n    return "+str(i) for i in range(3)]
    return Review({"p.py":texts[0]},"p.py",texts),"issue","hash"


PAIR = dict(id="S01",repo="test/repo")


class MainTests(unittest.TestCase):
    def test_diagnostic_limit_rejected_in_main_analysis(self):
        row = dict(seed=625,radius=15,generation=dict(seed=625,temperature=0.2,max_tokens=2048))
        check_settings(row)
        row["generation"]["max_tokens"] = 4096
        with self.assertRaises(ValueError):
            check_settings(row)

    def test_routing_opportunity_and_missing_reference(self):
        def row(task,metric,first,second,routed):
            return dict(id=task,methods=dict(M1=metric,M2=first,M3=second),
                        escalated=routed,investigator=dict(trace=[]))
        rows = [row("x","A","A","B",False),row("x","A","B",None,True),
                row("z","Denk","B","A",True),row("y","A",None,"A",False)]
        groups = route_outcomes(rows,{"x":"B","y":"A"})
        self.assertEqual(groups["agree"]["fixed"],1)
        self.assertEqual(groups["disagree"]["broken"],1)
        self.assertEqual(groups["disagree"]["invalid_investigator"],1)
        self.assertIsNone(groups["tie"]["delta_m3_m2"])
        self.assertEqual(groups["invalid"]["routed"],0)

    def test_resume_and_plan_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch("main_run.pairs",return_value=[PAIR]), patch("main_run.location",return_value=Path(__file__)), \
                    patch("main_run.read",return_value=tiny()):
                count = 0
                def interrupt(*args):
                    nonlocal count
                    count += 1
                    if count==3:
                        raise KeyboardInterrupt()
                    return unit(*args)
                with patch("main_run.unit",side_effect=interrupt),self.assertRaises(KeyboardInterrupt):
                    run(folder,["devstral"])
                self.assertEqual(run(folder,["devstral"]),(4,2,0))
                self.assertEqual(run(folder,["devstral"]),(0,6,0))
                with patch.dict(PLAN,radius=30),self.assertRaises(ValueError):
                    run(folder,["devstral"])

    def test_normalize_flips_and_keep_disagreement_missing(self):
        def participant(person,choices,flip):
            records = [dict(task=f"S0{i}",flip=flip,shown=dict(choice=c))
                       for i,c in enumerate(choices,1)]
            return dict(batch="test",person=person,pool="S",payload=dict(consent=1,records=records))
        gold,info = consensus([participant(1,["A","B","Denk","?"],0),
                               participant(2,["B","B","Denk","B"],1)],"test")
        self.assertEqual(gold,{"S01":"A","S03":"Denk"})
        self.assertEqual((info["submitted"],info["valid"],info["paired"]),(8,7,3))

    def test_errors_cost_and_random_control(self):
        role = dict(usage=[dict(total_tokens=10)],ms=1,trace=[])
        def row(t,routed,choice):
            return dict(id=t,repo=t,prompt="p",seed=625,methods=dict(M1="A",M2=choice,M3="B",
                M4="B" if routed else choice,M6=choice),reviewer=role,investigator=role,
                no_tools=role if routed else None,escalated=routed,role_errors={},total_ms=3)
        with patch.dict(PLAN,bootstrap=50):
            result = analyze([row("x",True,"A"),row("y",False,None)],{"x":"B","y":"A"})
        m = result["methods"]
        self.assertEqual(m["M4"]["accuracy"],0.5)
        self.assertEqual(m["M4"]["invalid"],1)
        self.assertEqual(m["M5"]["accuracy"],0.25)
        self.assertEqual(m["M5"]["role_ms"],3)
        self.assertEqual(m["M4"]["Denk"]["tasks"],0)
        self.assertEqual([m[k]["tokens"] for k in ("M2","M3","M4","M5","M6")],[20,20,30,30,30])
        self.assertEqual(result["comparisons"]["M4-M6_routed"]["fixed"],1)

    @patch("model_pilot.urlopen")
    def test_bad_outputs(self,send):
        def check():
            return unit(PAIR,"llama",LocalChat("demo",8000,625,True),*tiny(),None,"definitions")
        send.side_effect = lambda *a,**k:BytesIO(json.dumps(dict(model="demo",
            choices=[dict(message=dict(content="not-json"))])).encode())
        self.assertEqual(check()["role_errors"]["reviewer"],"invalid_response")
        def overflow(*a,**k):
            error = HTTPError("local",400,"Bad request",{},BytesIO(b"context too long"))
            self.addCleanup(error.close)
            raise error
        send.side_effect = overflow
        self.assertEqual(check()["role_errors"]["reviewer"],"context")
        send.side_effect = TimeoutError("test")
        self.assertEqual(check()["role_errors"]["reviewer"],"transport")

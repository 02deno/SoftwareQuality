import json
import sys
import unittest
from pathlib import Path
from langchain_core.messages import AIMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from experiment import random_routes
from chat_policy import ChatPolicy
from offline import OfflinePolicy
from repository import Review
from workflow import evaluate, route, run_role


def answer(choice="A"):
    return dict(choice=choice, clarity=-1, change=0, reason="Fixture",
                evidence=[dict(version="A",path="p.py",line=2,quote="return 1")])


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.texts = ["def f():\n    return 0\n", "def f():\n    return 1\n",
                      "def f():\n    if flag:\n        return 1\n    return 0\n"]
        self.review = Review({"p.py":self.texts[0]}, "p.py", self.texts)

    def test_routing(self):
        for a in ("A","B","Denk"):
            for b in ("A","B","Denk"):
                self.assertEqual(route(a,b), "tie" if "Denk" in (a,b)
                                 else "agree" if a==b else "disagree")
        self.assertEqual(route("A",None),"invalid")
        self.assertEqual(self.review.get_quality_metrics()["preference"],"A")
        one = evaluate(self.review,"test",lambda **kw:answer())
        self.assertIsNone(one["investigator"])
        self.assertEqual(one["methods"]["M4"],"A")
        both = evaluate(self.review,"test",lambda **kw:answer(),experiment=True)
        self.assertIsNotNone(both["investigator"])
        self.assertFalse(both["escalated"])

    def test_blind_investigation(self):
        def fake(**ctx):
            self.assertEqual(set(ctx),{"role","issue","sources","path","tools","history"})
            self.assertNotIn("get_quality_metrics",ctx["tools"])
            if ctx["role"]=="reviewer":
                self.assertFalse(ctx["tools"])
                return answer("B")
            if not ctx["history"]:
                return dict(tool="get_callees",version="A",args={"symbol":"p.f"})
            self.assertEqual(ctx["history"][0]["result"],[])
            return answer()
        result=evaluate(self.review,"test",fake)
        self.assertTrue(result["escalated"])
        self.assertEqual(result["methods"],{"M1":"A","M2":"B","M4":"A"})

    def test_budget_and_forbidden_tools(self):
        def loop(**ctx):
            return dict(tool="get_changed_blocks",version="A",args={})
        for role,limit in (("reviewer",0),("investigator",4)):
            r=run_role(self.review,"test",role,loop)
            self.assertEqual(len(r["trace"]),limit)
            self.assertIsNone(r["decision"])
            self.assertIn("budget",r["error"])
        r=run_role(self.review,"test","investigator",
                   lambda **kw:dict(tool="get_quality_metrics",version="A",args={}))
        self.assertIn("Unavailable",r["error"])

    def test_invalid_is_not_tie(self):
        for bad in ({"clarity": True},{"choice":"?"},{"change":3},{"evidence":[]},
                    {"evidence":[dict(version="A",path="p.py",line=2,quote="invented")]},
                    {"evidence":[dict(version="B",path="p.py",line=999,quote="return 1")]}):
            result=evaluate(self.review,"test",lambda **ctx:dict(answer(),**bad))
            self.assertIsNone(result["methods"]["M4"])
            self.assertTrue(result["error"])
        def timeout(**ctx):
            if ctx["role"]=="reviewer":
                return answer("Denk")
            raise TimeoutError("fixture")
        r=evaluate(self.review,"test",timeout)
        self.assertIsNone(r["final"])
        self.assertIn("TimeoutError",r["error"])

    def test_observation_drives_next_action(self):
        base="def a(): return 0\ndef b(): return 0\n"
        a="def helper(): return 1\ndef a(): return helper()\ndef b(): return helper()\n"
        b="def a(): return 1\ndef b(): return 1\n"
        review=Review({"m.py":base},"m.py",[base,a,b])
        r=run_role(review,"test","investigator",OfflinePolicy())
        self.assertIsNone(r["error"])
        self.assertEqual(r["trace"][2]["args"],{"symbol":"m.a"})
        self.assertEqual(r["decision"]["choice"],"A")
        reverse=Review({"m.py":base},"m.py",[base,b,a])
        self.assertEqual(run_role(reverse,"test","investigator",OfflinePolicy())["decision"]["choice"],"B")

    def test_matched_random_budget(self):
        rows=[dict(id=str(i),escalated=i<2,methods={"M2":"A","M3":"B"}) for i in range(5)]
        draws=list(random_routes(rows))
        self.assertEqual(len(draws),1000)
        self.assertTrue(all(list(r["decisions"].values()).count("B")==len(r["investigated"])==2 for r in draws))
        self.assertEqual(draws,list(random_routes(rows)))
        self.assertGreater(len({tuple(r["investigated"]) for r in draws}),1)

    def test_control_shares_route_but_has_no_tools(self):
        seen = []
        def fake(**ctx):
            seen.append(ctx)
            if ctx["role"] == "reviewer":
                return answer("Denk")
            return answer("B" if ctx["tools"] else "A")
        r = evaluate(self.review, "test", fake, experiment=True)
        self.assertEqual(len(seen), 3)
        self.assertTrue(seen[1]["tools"])
        self.assertEqual(dict(seen[1],tools={}),seen[2])
        self.assertEqual(r["methods"]["M4"],"B")
        self.assertEqual(r["methods"]["M6"],"A")
        self.assertEqual(r["no_tools"]["budget"],0)
        self.assertEqual(r["no_tools"]["trace"],[])
        agree = evaluate(self.review,"test",lambda **kw:answer(),experiment=True)
        self.assertIsNone(agree["no_tools"])
        self.assertEqual(agree["methods"]["M6"],agree["methods"]["M2"])

    def test_control_cannot_force_a_tool_or_corrupt_m4(self):
        def fake(**ctx):
            if ctx["role"] == "reviewer":
                return answer("B")
            if not ctx["tools"]:
                return dict(tool="get_changed_blocks",version="B",args={})
            return answer()
        r = evaluate(self.review,"test",fake,experiment=True)
        self.assertEqual(r["methods"]["M4"],"A")
        self.assertIsNone(r["methods"]["M6"])
        self.assertIn("budget",r["no_tools"]["error"])
        self.assertEqual(r["no_tools"]["trace"],[])

    def test_langchain_messages_and_tool_loop(self):
        calls = []
        class Model:
            schemas = []
            def bind_tools(self,schemas):
                self.schemas = schemas
                return self
            def invoke(self,messages):
                data = json.loads(messages[1].content)
                calls.append((messages[0].content,data,self.schemas))
                if self.schemas and not data["observations"]:
                    return AIMessage(content="",tool_calls=[dict(name="get_callers",
                        args={"version":"A","symbol":"p.f"},id="one")])
                return AIMessage(content=json.dumps(answer("B")))
        r = evaluate(self.review,"test",ChatPolicy(Model),experiment=True)
        self.assertEqual(len(calls),4)
        self.assertEqual(len(calls[1][2]),5)
        self.assertEqual(calls[2][1]["observations"][0]["result"],[])
        self.assertEqual(calls[1][:2],calls[3][:2])
        self.assertEqual(calls[3][2],[])
        self.assertEqual(r["methods"]["M6"],"B")

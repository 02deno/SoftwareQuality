import json
import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from model_pilot import LocalChat, attach_quotes, visible_lines, pointer_schema
from chat_policy import ChatPolicy
from code_context import excerpts
from repository import Review
from workflow import evaluate


class ContextPilotTests(unittest.TestCase):
    def test_only_exact_visible_locations_are_allowed(self):
        data = dict(path="p.py",sources={"A":"4 pass\n5  ","B":"7 return 1"},
                    observations=[dict(tool="get_function_source",version="B",
                                       result=dict(path="q.py",start=10,code="def f():\n    pass"))])
        lines = visible_lines(data)
        options = pointer_schema(lines)["properties"]["evidence"]["items"]["anyOf"]
        self.assertEqual([o["properties"]["line"]["enum"] for o in options],[[4],[7],[10,11]])
        def resolve(n):
            return json.loads(attach_quotes(json.dumps(dict(evidence=[
                dict(version="B",path="q.py",line=n)])),lines))
        self.assertEqual(resolve(11)["evidence"][0]["quote"],"    pass")
        with self.assertRaises(ValueError):
            resolve(7)

    def test_hidden_evidence_and_tool_access(self):
        base = "def hidden():\n    return 7\n" + "\n"*40 + "def g():\n    return 0"
        texts = [base, base[:-1]+"1", base[:-1]+"2"]
        review = Review({"p.py":base}, "p.py", texts)
        def policy(**ctx):
            self.assertTrue(ctx["numbered"])
            self.assertNotIn("hidden", ctx["sources"]["A"])
            self.assertIn("44     return 1", ctx["sources"]["A"])
            if ctx["tools"] and not ctx["history"]:
                return dict(tool="get_function_source", version="A", args={"symbol":"p.hidden"})
            return dict(choice="A", clarity=0, change=0, reason="test",
                        evidence=[dict(version="A",path="p.py",line=2,quote="return 7")])
        result = evaluate(review, "task", policy, True, radius=15)
        self.assertIn("outside", result["reviewer"]["error"])
        self.assertIsNone(result["investigator"]["error"])

    def test_ast_adds_original_signature(self):
        code = "@decorator\ndef f():\n" + "    pass\n"*25 + "    return 0"
        sources = {"base":code, "A":code[:-1]+"1", "B":code[:-1]+"2"}
        self.assertNotIn("decorator", excerpts(sources, 15)["A"])
        self.assertIn("1 @decorator", excerpts(sources, 15, expand=True)["A"])

    @patch("model_pilot.urlopen")
    def test_local_tool_request(self, send):
        response = dict(model="demo",choices=[{"message":{"tool_calls":[dict(
            id="x", function=dict(name="get_changed_blocks",arguments='{"version":"A"}'))]}}],
            usage=dict(prompt_tokens=12,completion_tokens=8,total_tokens=20))
        send.return_value = BytesIO(json.dumps(response).encode())
        p = ChatPolicy(lambda:LocalChat("demo",8000,625,True))
        step = p(role="investigator",issue="task",path="p.py",sources={"A":"45 code"},
                 tools={"get_changed_blocks":None},history=[],numbered=True)
        self.assertEqual(step, dict(tool="get_changed_blocks",version="A",args={}))
        self.assertEqual(p.usage[0]["total_tokens"],20)
        body = json.loads(send.call_args.args[0].data)
        self.assertEqual(json.loads(body["messages"][1]["content"])["sources"]["A"],"45 code")

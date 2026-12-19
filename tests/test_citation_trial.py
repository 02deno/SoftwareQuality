import json
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from chat_policy import ChatPolicy, tool_schema
from citation_trial import CitationChat
from experiment import run, citation_group
from model_pilot import LocalChat
from workflow import Decision


class CitationTests(unittest.TestCase):
    def test_limit_isolated_from_pilot_and_preserved_on_tool_binding(self):
        chat = CitationChat("test",8000,625,False,temperature=0.2,max_tokens=4096)
        for client in (chat, chat.bind_tools(self.tools.tools)):
            body,_ = client.request_body(self.messages)
            self.assertEqual(body["max_tokens"],4096)
            self.assertEqual(body["seed"],625)
            self.assertEqual(body["temperature"],0.2)
        self.assertEqual(self.client.settings()["max_tokens"],2048)
        self.assertEqual(LocalChat("test",8000,625,False).settings()["max_tokens"],2048)
        self.assertEqual(citation_group(2048),"citation-v2")
        self.assertEqual(citation_group(4096),"citation-v2-4096")
        with self.assertRaises(ValueError):
            citation_group(8192)

    def setUp(self):
        self.client = CitationChat("test",8000,625,True)
        self.tools = self.client.bind_tools([tool_schema("get_function_source","symbol")])
        self.messages = ChatPolicy(None).messages(role="investigator",issue="test",path="m.py",
            sources={"A":"1 local\n2   ","B":"1 branch"},numbered=True,
            history=[dict(tool="get_function_source",version="A",
                          result=dict(path="other.py",start=1,code="external\n  "))])
        self.decision = dict(choice="A",clarity=-1,change=0,reason="Example",citation="A:F1:1")

    def test_tool_and_direct(self):
        for client in [self.client,self.tools]:
            message = dict(content=json.dumps(self.decision))
            if client.tools:
                message = dict(tool_calls=[dict(id="t",function=dict(name="submit_decision",
                    arguments=json.dumps(self.decision)))])
            response = dict(model="test",choices=[dict(message=message,finish_reason="stop")])
            with patch("model_pilot.urlopen",return_value=BytesIO(json.dumps(response).encode())) as send:
                result = client.invoke(self.messages)
            body = json.loads(send.call_args.args[0].data)
            schema = (body["tools"][-1]["function"]["parameters"] if client.tools else
                      body["response_format"]["json_schema"]["schema"])
            self.assertEqual(schema["properties"]["citation"]["enum"],["A:1","B:1","A:F1:1"])
            self.assertNotIn("evidence",schema["required"])
            ref = Decision.model_validate_json(result.text).evidence[0]
            self.assertEqual((ref.path,ref.line,ref.quote),("other.py",1,"external"))

    def test_no_invented_or_blank_references(self):
        _,context = self.client.request_body(self.messages)
        for key in ["B:F1:1","A:F2:1","A:2","A:F1:2","A:1-2",1,["A:1"],None]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.client.decode_decision(json.dumps(dict(self.decision,citation=key)),context)
        with self.assertRaises(ValueError):
            self.client.decode_decision(json.dumps(dict(self.decision,evidence=[])),context)

    def test_original_protocol_kept(self):
        body,_ = LocalChat("test",8000,625,False).request_body(self.messages)
        schema = body["response_format"]["json_schema"]["schema"]
        self.assertIn("evidence",schema["required"])
        self.assertNotIn("citation",schema["properties"])
        with self.assertRaises(ValueError):
            run("P02",citation_trial=True)

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from study import Study, allocate, orient


class StudyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"db"
        self.cases = {"P01": {"lines": [["a"], ["b"], ["c","d"]],
                              "rows": [[0,0,0,True,False],[None,None,1,True,True]]}}
        self.app = Study(self.path,self.cases,2)
        self.tokens = [u["token"] for u in self.load(self.app.admin)["users"]]
        self.data = dict(clarity="-1",change="?",choice="A",reason="Örnek",line="A:1")

    def load(self, token, action="load", **args):
        return self.app.request(dict(token=token,action=action,**args))

    def start(self, t):
        return self.load(t,"consent",agree=True,experience="2")

    def test_distribution(self):
        groups = allocate(range(50),10)
        self.assertTrue(all(len(set(k for k,_ in g))==len(g)==10 for g in groups))
        self.assertEqual(sorted(sum(groups,[])), [(i,j) for i in range(50) for j in (0,1)])
        self.assertEqual(orient(orient(self.cases["P01"],1),1),self.cases["P01"])

    def test_private_resume(self):
        a,b = self.tokens
        with self.assertRaises(PermissionError):
            self.load("wrong")
        with self.assertRaises(ValueError):
            self.load(a,"draft",pos=1,rev=0,answer=self.data)
        self.start(a)
        self.load(a,"draft",pos=1,rev=0,answer=self.data)
        self.app = Study(self.path,self.cases,2)
        self.assertEqual(self.load(a)["answer"],self.data)
        self.assertTrue(self.load(b)["welcome"])
        self.assertEqual(self.start(b)["answer"],{})
        self.assertFalse(self.load(self.app.admin)["records"])
        for bad in (dict(line="B:99"),dict(choice=""),dict(reason=" "),dict(line="X:1")):
            with self.assertRaises(ValueError):
                self.load(a,"submit",pos=1,rev=1,answer={**self.data,**bad})
        with self.assertRaises(ValueError):
            self.load(a,"draft",pos=1,rev=0,answer=self.data)

    def test_paired_votes(self):
        for t in self.tokens:
            flip = len(self.start(t)["case"]["lines"][1])==2
            data = dict(self.data,choice="B",clarity="1") if flip else self.data
            self.assertTrue(self.load(t,"submit",rev=0,pos=1,answer=data)["done"])
            with self.assertRaises(ValueError):
                self.load(t,"draft",rev=1,pos=1,answer=self.data)
        panel = self.load(self.app.admin)
        self.assertEqual((panel["agree"],panel["paired"]),(1,1))
        for row in panel["records"]:
            self.assertEqual((row["choice"],row["clarity"],row["change"]),("A",-1,None))
            self.assertNotIn("token",row)

    def test_pause_and_optional_line(self):
        cases = {k: self.cases["P01"] for k in ["P01", "P02"]}
        self.app = Study(self.path.with_name("two"), cases, 2)
        token = self.load(self.app.admin)["users"][0]["token"]
        self.start(token)
        answer = dict(self.data, line="")
        self.load(token,"draft",answer=answer,rev=0,pos=1,visible_ms=125)
        self.assertEqual(self.load(token)["visible_ms"],125)
        pause = self.load(token,"submit",answer=answer,rev=1,pos=1,visible_ms=200)
        self.assertTrue(pause["between"])
        self.assertEqual(self.load(token),pause)
        with self.assertRaises(ValueError):
            self.load(token,"submit",answer=answer,rev=0,pos=2)
        self.assertEqual(self.load(token,"start",pos=2)["visible_ms"],0)
        record = self.load(self.app.admin)["records"][0]
        self.assertEqual(record["visible_seconds"],0.2)
        self.assertEqual(record["shown"]["line"],"")

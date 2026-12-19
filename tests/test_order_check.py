import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from order_check import compare, TASKS
from citation_trial import citation_map


class OrderTest(unittest.TestCase):
    def setUp(self):
        common = dict(policy="x",revision="y",prompt="definitions",generation={},radius=15,
                      mode="experiment",context="ast-v1",response_protocol="v1",simulated=False)
        self.ab = {t:dict(common,id=t,run="ab",input_sha256="original",
                          methods={"M1":"A","M4":"B"}) for t in TASKS}
        self.ba = [dict(common,id=t,reference_run="ab",presentation="BA",
                        input_sha256="swapped",original_sha256="original",methods={"M1":"B","M4":y})
                   for t,y in zip(sorted(TASKS),["A","B","Denk",None,"A"])]

    def test_pair_types(self):
        self.ab["P05"]["methods"]["M4"]="Denk"
        self.ba[4]["methods"]["M4"]="Denk"
        self.assertEqual(compare(self.ab,self.ba)["M4"],dict(valid=4,same_patch_or_tie=2,
                         same_position=1,tie_switch=1,first_ab=0,first_ba=1))

    def test_wrong_input_or_config(self):
        for key,value in [("original_sha256","wrong"),("input_sha256","original"),
                          ("radius",30),("simulated",True),("id","P02")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(self.ab,[dict(self.ba[0],**{key:value}),*self.ba[1:]])

    def test_simulation_only_reports_metrics(self):
        self.assertEqual(list(compare(self.ab,[dict(r,simulated=True) for r in self.ba])),["M1"])
        self.ba[0]["methods"]["M1"]="A"
        with self.assertRaises(ValueError):
            compare(self.ab,self.ba)

    def test_visible_citation_keys(self):
        lines = {("A","p",3):"x", ("B","p",3):"y", ("A","q",3):"z", ("A","p",4):" "}
        refs,files = citation_map(lines,"p")
        self.assertEqual(files,{"F1":"q"})
        self.assertEqual(set(refs),{"A:3","B:3","A:F1:3"})
        self.assertEqual(refs["B:3"],dict(version="B",line=3,path="p"))

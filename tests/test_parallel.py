import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"src"))
sys.path.insert(0,str(root/"scripts"))
from main_run import run, dispatch
from repository import Review
from serve_pilot import command


class ParallelTests(unittest.TestCase):
    def test_server_limits(self):
        for name,path in [("devstral",None),("gpt-oss",None),("llama","/snapshot")]:
            for width in [1,2,4,8]:
                cmd = command(name,8000,path,concurrency=width)
                self.assertEqual(cmd[cmd.index("--max-num-seqs")+1],str(width))
                self.assertEqual(cmd[cmd.index("--host")+1],"127.0.0.1")

    def test_parallelism_is_bounded(self):
        lock = Lock()
        gate = Barrier(4,timeout=10)
        active = peak = 0
        def fake(job):
            nonlocal active,peak
            with lock:
                active += 1
                peak = max(active,peak)
            if job<4:
                gate.wait()
            with lock:
                active -= 1
            return job
        with patch("main_run.execute",side_effect=fake):
            self.assertEqual(sorted(dispatch(range(12),4)),list(range(12)))
        self.assertEqual(peak,4)

    def test_interrupted_unit_resumes_without_losing_siblings(self):
        task = dict(id="S01",repo="example")
        def read(pair):
            texts = ["def f(): return "+str(i) for i in range(3)]
            return Review({"p.py":texts[0]},"p.py",texts),"example","abc"
        gate = Barrier(4,timeout=10)
        def fake(pair,key,client,review,issue,digest,context,prompt):
            if prompt=="definitions" or client.seed==625:
                gate.wait()
            errors = {"reviewer":"transport"} if (prompt,client.seed)==("definitions",625) else {}
            return dict(id=pair["id"],policy=key,prompt=prompt,seed=client.seed,role_errors=errors)
        with tempfile.TemporaryDirectory() as tmp, patch("main_run.pairs",return_value=[task]), \
                patch("main_run.location",return_value=Path(__file__)),patch("main_run.read",side_effect=read):
            folder = Path(tmp)
            dest = folder/"simulation/devstral"
            with patch("main_run.unit",side_effect=fake), self.assertRaises(SystemExit):
                run(folder,["devstral"],concurrency=4)
            saved = {p:p.read_bytes() for p in dest.glob("S*.json")}
            self.assertGreaterEqual(len(saved),3)
            self.assertTrue((dest/"S01-definitions-625.interrupted").exists())
            self.assertFalse((dest/"S01-definitions-625.json").exists())
            with self.assertRaises(ValueError):
                run(folder,["devstral"],concurrency=2)
            self.assertEqual(run(folder,["devstral"],concurrency=4),(6-len(saved),len(saved),0))
            for p,data in saved.items():
                self.assertEqual(p.read_bytes(),data)
            self.assertEqual(run(folder,["devstral"],concurrency=4),(0,6,0))
            timing = list(dest.parent.glob("timing-*.json"))
            self.assertEqual(len(timing),1)
            self.assertEqual(json.loads(timing[0].read_bytes())["concurrency"],4)

    def test_pair_limit_keeps_full_manifest_for_resume(self):
        tasks = [dict(id=f"S{i:02}",repo="example") for i in range(1,4)]
        def read(pair):
            texts = ["def f(): return "+str(i) for i in range(3)]
            return Review({"p.py":texts[0]},"p.py",texts),"example","abc"
        def fake(pair,key,client,review,issue,digest,context,prompt):
            return dict(id=pair["id"],policy=key,prompt=prompt,seed=client.seed,role_errors={})
        with tempfile.TemporaryDirectory() as tmp, patch("main_run.pairs",return_value=tasks), \
                patch("main_run.location",return_value=Path(__file__)),patch("main_run.read",side_effect=read), \
                patch("main_run.unit",side_effect=fake):
            folder = Path(tmp)
            dest = folder/"simulation/devstral"
            self.assertEqual(run(folder,["devstral"],limit_pairs=2),(12,0,0))
            self.assertEqual(len(json.loads((dest/"manifest.json").read_bytes())["inputs"]),3)
            self.assertEqual(run(folder,["devstral"]),(6,12,0))
            self.assertEqual(len(list(dest.glob("S*.json"))),18)

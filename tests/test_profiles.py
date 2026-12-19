import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from serve_pilot import command, dense_copy, PROFILES, served_name
import model_pilot


class ProfileTests(unittest.TestCase):
    def test_dense_config_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"snapshot"
            src.mkdir()
            target = Path(tmp)/"copy"
            target.mkdir()
            original = src/"config.json"
            for fmt in ["sparse", "dense"]:
                q = {"actorder":"group", "sparsity_config":{"format":fmt}}
                original.write_text(json.dumps({"quantization_config":q}))
                if fmt == "sparse":
                    with self.assertRaises(ValueError):
                        dense_copy(src,target)
                else:
                    dense_copy(src,target)
            self.assertEqual(json.loads(original.read_bytes())["quantization_config"],q)
            self.assertEqual(json.loads((target/"config.json").read_bytes()),
                             {"quantization_config":{"actorder":"group"}})
            cmd = command("llama",8000,target)
            self.assertEqual(cmd[2],str(target))
            self.assertNotIn("--revision",cmd)

    def test_revision_and_port(self):
        for key, cfg in PROFILES.items():
            cmd = command(key,8111)
            self.assertRegex(cfg["revision"], r"^[a-f0-9]{40}$")
            self.assertEqual(cmd.count(cfg["revision"]),2)
            self.assertIn(served_name(key),cmd)
            self.assertIn("8111",cmd)
            self.assertIn("127.0.0.1",cmd)

    @patch("model_pilot.run")
    @patch("model_pilot.urlopen")
    def test_live_profile_has_preflight(self, fetch, run):
        for key in PROFILES:
            fetch.return_value = BytesIO(json.dumps({"data":[{"id":served_name(key)}]}).encode())
            with patch.object(sys,"argv",["pilot","--profile",key,"--live","--pilot","P01"]):
                model_pilot.main()
            self.assertEqual(run.call_args.kwargs["revision"],PROFILES[key]["revision"])
            self.assertFalse(run.call_args.kwargs["simulated"])
        self.assertEqual(run.call_count,len(PROFILES)*2)

    @patch("model_pilot.run")
    @patch("model_pilot.urlopen")
    def test_wrong_model(self, fetch, run):
        fetch.return_value = BytesIO(b'{"data":[{"id":"wrong"}]}')
        with patch.object(sys,"argv",["pilot","--live","--profile","llama"]), patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                model_pilot.main()
        run.assert_not_called()

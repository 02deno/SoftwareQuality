"""Run on the rented Linux host. Default prints the command, without installing anything."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from model_files import PROFILES, served_name

VERSION = "0.35.0"
PARSERS = {"devstral":"mistral", "gpt-oss":"openai", "llama":"llama3_json"}


def command(key, port):
    p = PROFILES[key]
    return ["vllm","serve",p["repo"],"--revision",p["revision"],
            "--tokenizer-revision",p["revision"],"--served-model-name",served_name(key),
            "--host","127.0.0.1","--port",str(port),"--max-model-len","32768",
            "--max-num-seqs","1","--gpu-memory-utilization","0.90",
            "--generation-config","vllm","--enable-auto-tool-choice",
            "--tool-call-parser",PARSERS[key]] + (
                ["--attention-backend","TRITON_ATTN"] if key=="gpt-oss" else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",choices=PROFILES)
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--start",action="store_true")
    args = parser.parse_args()
    cmd = command(args.profile,args.port)
    print(shlex.join(cmd), flush=True)
    if not args.start:
        return
    if sys.platform != "linux":
        parser.error("Start only on a Linux GPU host")
    subprocess.run(["nvidia-smi","--query-gpu=name,memory.free,driver_version","--format=csv"],check=True)
    env = ROOT/".venv-vllm"
    if not shutil.which("uv"):
        parser.error("Install uv on the GPU host first (python3 -m pip install uv)")
    python = str(env/"bin/python")
    if not Path(python).exists():
        subprocess.run(["uv","venv","--python","3.12",str(env)],check=True)
    subprocess.run(["uv","pip","install","--python",python,"vllm=="+VERSION,
                    "--torch-backend=auto"],check=True)
    cmd[0] = str(env/"bin/vllm")
    process_env = os.environ.copy()
    process_env["PATH"] = str(env/"bin")+os.pathsep+process_env.get("PATH","")
    subprocess.run(cmd,check=True,env=process_env)


if __name__ == "__main__":
    main()

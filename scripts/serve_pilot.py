"""Run on the rented Linux host. Default prints the command, without installing anything."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from model_files import PROFILES, served_name

VERSION = "0.35.0"
PARSERS = {"devstral":"mistral", "gpt-oss":"openai", "llama":"llama3_json"}


def dense_copy(snapshot, target):
    """Keep the pinned checkpoint intact. Only discard legacy dense metadata."""
    config = json.loads((snapshot/"config.json").read_bytes())
    quant = config["quantization_config"]
    if quant["sparsity_config"]["format"] != "dense":
        raise ValueError("Cannot remove non-dense sparsity metadata")
    del quant["sparsity_config"]
    for item in snapshot.iterdir():
        if item.name != "config.json":
            (target/item.name).symlink_to(item.absolute())
    (target/"config.json").write_text(json.dumps(config), encoding="utf8")


def command(key, port, local=None, *, concurrency=1):
    p = PROFILES[key]
    source = [str(local)] if local else [p["repo"],"--revision",p["revision"],
            "--tokenizer-revision",p["revision"]]
    return ["vllm","serve",*source,"--served-model-name",served_name(key),
            "--host","127.0.0.1","--port",str(port),"--max-model-len","32768",
            "--max-num-seqs",str(concurrency),"--gpu-memory-utilization","0.90",
            "--generation-config","vllm","--enable-auto-tool-choice",
            "--tool-call-parser",PARSERS[key]] + (
                ["--attention-backend","TRITON_ATTN"] if key=="gpt-oss" else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",choices=PROFILES)
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--concurrency",type=int,choices=(1,2,4,8),default=1)
    parser.add_argument("--start",action="store_true")
    args = parser.parse_args()
    llama = args.profile == "llama"
    version = "0.24.0" if llama else VERSION
    print(f"vLLM {version}" + (" (local dense metadata copy on start)" if llama else ""))
    cmd = command(args.profile,args.port,concurrency=args.concurrency)
    print(shlex.join(cmd), flush=True)
    if not args.start:
        return
    if sys.platform != "linux":
        parser.error("Start only on a Linux GPU host")
    subprocess.run(["nvidia-smi","--query-gpu=name,memory.free,driver_version","--format=csv"],check=True)
    env = ROOT/(".venv-vllm-024" if llama else ".venv-vllm")
    if not shutil.which("uv"):
        parser.error("Install uv on the GPU host first (python3 -m pip install uv)")
    python = str(env/"bin/python")
    if not Path(python).exists():
        subprocess.run(["uv","venv","--python","3.12",str(env)],check=True)
    packages = ["vllm=="+version]
    if llama:
        packages.append("compressed-tensors==0.17.0")
    subprocess.run(["uv","pip","install","--python",python,*packages,
                    "--torch-backend=auto"],check=True)
    process_env = os.environ.copy()
    process_env["PATH"] = str(env/"bin")+os.pathsep+process_env.get("PATH","")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        if llama:
            p = PROFILES["llama"]
            download = ("from huggingface_hub import snapshot_download; import sys; "
                        "print(snapshot_download(sys.argv[1], revision=sys.argv[2], "
                        "allow_patterns=['*.json','*.jinja','*.model','*.txt','model*.safetensors']))")
            source = subprocess.check_output([python,"-c",download,p["repo"],p["revision"]],
                                             text=True,env=process_env).strip()
            dense_copy(Path(source), Path(tmp))
            cmd = command(args.profile,args.port,tmp,concurrency=args.concurrency)
        cmd[0] = str(env/"bin/vllm")
        subprocess.run(cmd,check=True,env=process_env)


if __name__ == "__main__":
    main()

"""Blinded, restartable main experiment. Defaults to a local simulation."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
from time import perf_counter

from langsmith import tracing_context

from benchmark import ROOT
from chat_policy import ChatPolicy
from code_context import excerpts
from main_inputs import pairs, read, location
from model_files import PROFILES, served_name
from model_pilot import LocalChat, check_server
from workflow import evaluate

PLAN = json.loads((ROOT/"configs/experiment.json").read_bytes())
ROLES = ("reviewer","investigator","no_tools")


def freeze(folder, key, live, sample, concurrency=1):
    files = ["chat_policy","workflow","code_context","main_run","model_pilot","model_files"]
    code = {n:sha256(Path(__file__).with_name(n+".py").read_bytes()).hexdigest() for n in files}
    manifest = dict(plan=PLAN, key=key, profile=PROFILES[key], simulated=not live, concurrency=concurrency,
                    inputs=[location(p).name for p in sample],code=code)
    folder.mkdir(parents=True,exist_ok=True)
    file = folder/"manifest.json"
    if file.exists():
        if json.loads(file.read_bytes()) != manifest:
            raise ValueError("Configuration or source changed. Use a separate --output directory.")
    else:
        atomic(file,manifest)


def atomic(path,data):
    tmp = path.with_suffix(".part")
    with tmp.open("w",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def cells(folder,task):
    for prompt in PLAN["prompts"]:
        for seed in PLAN["seeds"]:
            yield folder/f"{task}-{prompt}-{seed}.json",prompt,seed


def error_type(message):
    if not message:
        return None
    if message.startswith(("HTTPError:","URLError:","TimeoutError:","Connection","OSError:")):
        return "transport"
    if "Context length" in message:
        return "context"
    if "Output token" in message:
        return "output_limit"
    if "Unexpected served model" in message:
        return "server"
    if "tool" in message.lower() or "symbol" in message.lower() or "KeyError" in message:
        return "tool"
    if "Evidence" in message:
        return "evidence"
    return "invalid_response"


def unit(pair,key,client,review,issue,digest,context,prompt):
    start = perf_counter()
    with tracing_context(enabled=False):
        out = evaluate(review,issue,ChatPolicy(lambda:client,prompt),True,context=context)
    errors = {k:error_type(out[k]["error"]) for k in ROLES if out[k] and out[k]["error"]}
    usage = [u for k in ROLES for u in (out[k] or {}).get("usage",[])]
    return dict(id=pair["id"],repo=pair["repo"],policy=key,revision=PROFILES[key]["revision"],
                prompt=prompt,seed=client.seed,radius=PLAN["radius"],input_sha256=digest,
                generation=client.settings(),simulated=not client.live,role_errors=errors,
                api_calls=len(usage) if client.live else 0,
                total_ms=round(1000*(perf_counter()-start),2),**out)


def execute(job):
    file,args = job
    row = unit(*args)
    if set(row["role_errors"].values()) & {"transport","server"}:
        atomic(file.with_suffix(".interrupted"),row)
        raise SystemExit(f"Server interrupted at {file.name}. Resume with the same command.")
    atomic(file,row)
    return bool(row["role_errors"])


def dispatch(jobs,concurrency):
    """Keep no queued backlog. On failure, let in-flight units checkpoint."""
    if concurrency==1:
        for job in jobs:
            yield execute(job)
        return
    it = iter(jobs)
    active = set()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while True:
            while len(active)<concurrency:
                job = next(it,None)
                if job is None:
                    break
                active.add(pool.submit(execute,job))
            if not active:
                break
            finished,active = wait(active,return_when=FIRST_COMPLETED)
            for future in finished:
                yield future.result()


def run(folder,keys,live=False,port=8000,concurrency=1,limit_pairs=None):
    if concurrency not in (1,2,4,8) or not keys or len(set(keys))!=len(keys):
        raise ValueError("Invalid concurrency or duplicate profiles")
    sample = pairs()
    if limit_pairs is not None and (limit_pairs < 1 or limit_pairs > len(sample)):
        raise ValueError("Invalid pair limit")
    missing = [p["id"] for p in sample if not location(p).is_file()]
    if missing:
        raise SystemExit(f"Run src/main_inputs.py first. Missing {missing}")
    selected = sample if limit_pairs is None else sample[:limit_pairs]
    dirs = {k:folder/("live" if live else "simulation")/k for k in keys}
    clients = {}
    for i,key in enumerate(keys):
        freeze(dirs[key],key,live,sample,concurrency)
        clients[key] = (served_name(key),port+i)
    checked = set()
    done = skipped = errors = 0
    started = perf_counter()
    def prepare(pair):
        nonlocal skipped, errors
        pending = []
        for k,d in dirs.items():
            for file,prompt,seed in cells(d,pair["id"]):
                if file.exists():
                    saved = json.loads(file.read_bytes())
                    if (saved["id"],saved["policy"],saved["prompt"],saved["seed"]) != (pair["id"],k,prompt,seed):
                        raise ValueError(f"Mismatched checkpoint {file}")
                    skipped += 1
                    errors += bool(saved["role_errors"])
                else:
                    pending.append((k,file,prompt,seed))
        if not pending:
            return
        review,issue,digest = read(pair)
        review.get_changed_blocks = lru_cache(maxsize=3)(review.get_changed_blocks)
        context = excerpts({v:g.files[review.path] for v,g in review.graphs.items()},
                           PLAN["radius"],expand=True)
        for key,file,prompt,seed in pending:
            name,number = clients[key]
            if live and key not in checked:
                check_server(name,number)
                checked.add(key)
            client = LocalChat(name,number,seed,live,temperature=PLAN["temperature"])
            yield file,(pair,key,client,review,issue,digest,context,prompt)

    # Only keep two repository graphs resident even when eight units are active.
    for index in range(0,len(selected),2):
        group = selected[index:index+2]
        jobs = (job for pair in group for job in prepare(pair))
        for failed in dispatch(jobs,concurrency):
            errors += failed
            done += 1
        print(group[-1]["id"],"new",done,"errors",errors,flush=True)
    elapsed = perf_counter()-started
    if done:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        atomic(next(iter(dirs.values())).parent/f"timing-{stamp}.json",
               dict(profiles=keys,concurrency=concurrency,new=done,resumed=skipped,
                    wall_seconds=elapsed,units_per_hour=done*3600/elapsed))
    print("saved",done,"resumed",skipped,"units with errors",errors)
    return done,skipped,errors


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=PROFILES,action="append")
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--concurrency",type=int,choices=(1,2,4,8),default=1)
    parser.add_argument("--limit-pairs",type=int)
    parser.add_argument("--output",type=Path,default=ROOT/"results/raw/main-v1")
    args = parser.parse_args()
    if args.live and not args.profile:
        parser.error("--live requires an explicit --profile")
    if args.profile and len(args.profile)!=len(set(args.profile)):
        parser.error("Duplicate profile")
    run(args.output,args.profile or list(PROFILES),args.live,args.port,args.concurrency,args.limit_pairs)

"""Compare serial and parallel P01/P02 execution. Offline unless --live."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from time import perf_counter

from benchmark import CACHE_ONLY, ROOT, load_benchmark
from code_context import excerpts
from main_run import PLAN, atomic, dispatch
from model_files import PROFILES, served_name
from model_pilot import LocalChat, check_server
from prompts import issue_for
from report import MANIFEST, replay
from repository import Review, snapshot


def pilot_inputs():
    token = CACHE_ONLY.set(True)
    try:
        tasks = load_benchmark()
        inputs = []
        for pair in json.loads(MANIFEST.read_bytes())["matches"]:
            if pair["id"] not in ("P01","P02"):
                continue
            task = tasks[pair["task"]]
            texts = replay(pair,task)
            issue = issue_for(pair,task)
            digest = sha256(json.dumps([issue,*texts]).encode()).hexdigest()
            review = Review(snapshot(pair),pair["path"],texts)
            context = excerpts(dict(zip(("base","A","B"),texts,strict=True)),PLAN["radius"],expand=True)
            inputs.append((pair,review,issue,digest,context))
        if sorted(x[0]["id"] for x in inputs)!=["P01","P02"]:
            raise ValueError("Missing pilot tasks")
        return inputs
    finally:
        CACHE_ONLY.reset(token)


def measure(inputs,key,port,live,folder,workers):
    folder.mkdir()
    jobs = []
    for seed in PLAN["seeds"][:2]:
        for prompt in PLAN["prompts"]:
            for pair,review,issue,digest,context in inputs:
                client = LocalChat(served_name(key),port,seed,live,temperature=PLAN["temperature"])
                path = folder/f"{pair['id']}-{prompt}-{seed}.json"
                jobs.append((path,(pair,key,client,review,issue,digest,context,prompt)))
    start = perf_counter()
    errors = sum(dispatch(jobs,workers))
    seconds = perf_counter()-start
    rows = [json.loads(path.read_bytes()) for path,_ in jobs]
    stats = dict(concurrency=workers,units=len(rows),errors=errors,wall_seconds=seconds,
                 units_per_hour=len(rows)*3600/seconds,api_calls=sum(r["api_calls"] for r in rows),
                 tools=sum(len(r["investigator"]["trace"]) for r in rows))
    return stats,rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=PROFILES,required=True)
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--concurrency",type=int,choices=(2,4,8),default=4)
    parser.add_argument("--parallel-first",action="store_true",help="Reverse order to assess warm-cache bias")
    parser.add_argument("--hourly",type=float)
    args = parser.parse_args()
    if args.hourly is not None and (not args.live or not 0 < args.hourly < float("inf")):
        parser.error("Use a positive hourly price with --live only")
    inputs = pilot_inputs()
    if args.live:
        check_server(served_name(args.profile),args.port)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = ROOT/"results/raw/throughput"/stamp
    folder.mkdir(parents=True)
    results = dict(profile=args.profile,simulated=not args.live,hourly=args.hourly,runs=[])
    widths = (args.concurrency,1) if args.parallel_first else (1,args.concurrency)
    for width in widths:
        stats,rows = measure(inputs,args.profile,args.port,args.live,folder/str(width),width)
        if args.hourly:
            stats["estimated_300_usd"] = args.hourly*300/stats["units_per_hour"]
        results["runs"].append(stats)
        print(stats,flush=True)
        if len(results["runs"])==1:
            baseline = rows
        else:
            for a,b in zip(baseline,rows,strict=True):
                if any(a[k]!=b[k] for k in ("id","prompt","seed","generation","input_sha256","revision")):
                    raise ValueError("Unmatched benchmark inputs")
            times = {r["concurrency"]:r["wall_seconds"] for r in results["runs"]}
            results["speedup"] = times[1]/times[args.concurrency]
            results["method_changes"] = sum(a["methods"]!=b["methods"] for a,b in zip(baseline,rows))
            print("speedup",results["speedup"],"changed units",results["method_changes"])
        atomic(folder/"summary.json",results)
    print(folder.relative_to(ROOT))


if __name__=="__main__":
    main()

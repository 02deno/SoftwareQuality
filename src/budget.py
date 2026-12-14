"""Offline, uncached planning estimates. Never invokes a model or loads human answers."""
import argparse
import json
import os
from pathlib import Path
from statistics import mean

import tiktoken

from benchmark import CACHE, CACHE_ONLY, ROOT, load_benchmark
from chat_policy import ChatPolicy, PROMPTS, tool_schema
from prompts import issue_for
from report import MANIFEST, replay
from workflow import BUDGET, TOOLS

# Standard text prices per million tokens, checked 2026-12-14.
RATES = {"gpt-6-luna":(0.10,0.50), "gpt-6.1-terra":(1,5), "gpt-6.2-sol":(2,10)}


def estimate(inputs, extra, *, calls, fraction, repeats, decision, request):
    """One Reviewer, one full Investigator and fraction of one M6 per input."""
    if len(extra)!=calls+1 or not 0 <= calls <= BUDGET or not 0 <= fraction <= 1:
        raise ValueError("Invalid scenario")
    runs = len(inputs)*repeats
    controls = int(runs*fraction+0.5)
    turns = runs*(2+calls)+controls
    # Every turn resends the full task. Extra includes growing history and tool schemas.
    sent = generated = weighted_input = weighted_output = long_requests = 0
    for size in inputs:
        # Spread the expected M6 calls uniformly across tasks for the forecast.
        steps = [(size,decision,repeats+controls/len(inputs))]
        steps.extend((size+overhead, request if i<calls else decision, repeats)
                     for i,overhead in enumerate(extra))
        for incoming,outgoing,weight in steps:
            long = incoming > 272_000
            sent += incoming*weight
            generated += outgoing*weight
            long_requests += long*weight
            weighted_input += incoming*weight*(2 if long else 1)
            weighted_output += outgoing*weight*(1.5 if long else 1)
    costs = {model:round((weighted_input*i+weighted_output*o)/1_000_000,4) for model,(i,o) in RATES.items()}
    return dict(roles=runs*2+controls,requests=turns,long_requests=round(long_requests),
                input_tokens=round(sent),output_tokens=round(generated),
                standard_usd=costs)


def measure(trace_file, decision=1000, request=150):
    traces = [json.loads(line) for line in trace_file.read_text(encoding="utf8").splitlines()]
    if len(traces)!=5 or {r["id"] for r in traces}!={f"P{i:02}" for i in range(1,6)}:
        raise ValueError("Use a complete five-pilot experiment")
    if any(not r["simulated"] or r["mode"]!="experiment" or r["investigator"]["error"]
           or len(r["investigator"]["trace"])!=BUDGET for r in traces):
        raise ValueError("Expected offline traces with four calls per pilot")
    if decision<=0 or request<=0:
        raise ValueError("Output assumptions must be positive")
    os.environ.setdefault("TIKTOKEN_CACHE_DIR",str(CACHE))
    enc=tiktoken.get_encoding("o200k_base")
    count=lambda text:len(enc.encode_ordinary(text))
    schema=count(json.dumps([tool_schema(k,v) for k,v in TOOLS.items()]))
    overhead=[]
    for row in traces:
        steps=row["investigator"]["trace"]
        clean=[{k:v for k,v in e.items() if k!="ms"} for e in steps]
        overhead.append([count(json.dumps(clean[:i],ensure_ascii=False))-count("[]")
                         for i in range(BUDGET+1)])
    token=CACHE_ONLY.set(True)
    sizes={}
    try:
        tasks=load_benchmark()
        for p in json.loads(MANIFEST.read_text(encoding="utf8"))["matches"]:
            if not p["id"].startswith(("P","S")):
                continue
            task=tasks[p["task"]]
            texts=replay(p,task)
            sources=dict(zip(("base","A","B"),texts,strict=True))
            sizes[p["id"]]={}
            for prompt in PROMPTS:
                messages=ChatPolicy(None,prompt).messages(role="reviewer",path=p["path"],
                    issue=issue_for(p,task),sources=sources,history=[])
                sizes[p["id"]][prompt]=sum(count(m.content) for m in messages)
    finally:
        CACHE_ONLY.reset(token)
    if len(sizes)!=55:
        raise ValueError("Expected 5 pilot and 50 main pairs")
    results={}
    for scope,prefix,prompts,reps in [
            ("pilot_once","P",["definitions"],1),("pilot","P",PROMPTS,3),("main","S",PROMPTS,3)]:
        inputs=[v[q] for k,v in sizes.items() if k.startswith(prefix) for q in prompts]
        results[scope]=dict(min=min(inputs),mean=round(mean(inputs)),max=max(inputs))
        for name,calls,fraction in [("light",0,0),("planning",2,.5),("heavy",4,1)]:
            # Tool definitions are bound until the four-call limit is reached.
            extra=[mean(row[i] for row in overhead)+(schema if i<BUDGET else 0) for i in range(calls+1)]
            results[scope][name]=estimate(inputs,extra,calls=calls,fraction=fraction,
                                         repeats=reps,decision=decision,request=request)
    return dict(encoding=enc.name,decision_tokens=decision,tool_request_tokens=request,
                prices=RATES,trace_run=traces[0]["run"],sizes=sizes,scenarios=results)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("trace_file",type=Path)
    cli.add_argument("--decision",type=int,default=1000)
    cli.add_argument("--request",type=int,default=150)
    args=cli.parse_args()
    result=measure(args.trace_file,args.decision,args.request)
    target=args.trace_file.parent/f"budget-{args.decision}-{args.request}.json"
    target.write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result["scenarios"],indent=2))
    print(target)

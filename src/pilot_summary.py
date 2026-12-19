"""Aggregate only complete, paired live pilot runs. No participant data is read."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import mean, median

from benchmark import ROOT
from chat_policy import PROMPTS
from model_files import PROFILES, served_name

TASKS = {f"P{i:02}" for i in range(1,6)}
ROLES = ("reviewer","investigator","no_tools")


def collect(folder, start, stop=None):
    runs, checksums = {}, {}
    names = {served_name(k):k for k in PROFILES}
    for path in sorted(folder.glob("*/runs.jsonl")):
        stamp = path.parent.name
        if stamp < start or (stop and stamp>stop):
            continue
        rows = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
        if not rows or rows[0]["simulated"]:
            continue
        if len(rows)!=5 or {r["id"] for r in rows}!=TASKS:
            raise ValueError(f"Expected a five-task run: {stamp}")
        first = rows[0]
        key = names[first["policy"]]
        cell = key,first["radius"],first["prompt"]
        if cell in runs:
            raise ValueError(f"Duplicate run {cell}. Narrow the time range.")
        for r in rows:
            if (r["simulated"] or r["policy"]!=served_name(key)
                    or r["revision"]!=PROFILES[key]["revision"]
                    or (r["radius"],r["prompt"])!=cell[1:] or r["run"]!=stamp
                    or r["response_protocol"]!="visible-lines-v1"
                    or r["generation"]!=dict(seed=625,temperature=0.2,max_tokens=2048)):
                raise ValueError(f"Configuration mismatch in {stamp}")
            if checksums.setdefault(r["id"],r["input_sha256"])!=r["input_sha256"]:
                raise ValueError(f"Input changed for {r['id']}")
        runs[cell] = rows
    return runs


def summarize(rows, hourly):
    by_id = {(r["id"],r["prompt"]):r for r in rows}
    if set(by_id)!={(k,p) for k in TASKS for p in PROMPTS} or len(rows)!=len(by_id):
        raise ValueError("Incomplete or duplicated pilot matrix")
    valid = [r for r in rows if not r.get("error") and not r.get("role_errors")]
    def votes(r):
        return r.get("methods",{})
    paired = []
    for task in sorted(TASKS):
        a,b = [votes(by_id[task,p]).get("M4") for p in PROMPTS]
        if a and b:
            paired.append(a==b)
    errors = Counter(k for r in rows for k in r.get("role_errors",{}))
    tools = Counter(t["tool"] for r in rows for t in (r.get("investigator") or {}).get("trace",[]))
    seconds = [r["total_ms"]/1000 for r in rows]
    routed = [r for r in rows if r.get("escalated")]
    used = [u for r in rows for role in ROLES for u in (r.get(role) or {}).get("usage",[]) if u]
    return dict(model=rows[0]["policy"],radius=rows[0]["radius"],units=len(rows),
        valid=len(valid),valid_m4=sum(bool(votes(r).get("M4")) for r in rows),
        routed=len(routed),changed=sum(bool(votes(r).get("M4")) and
            votes(r)["M4"]!=votes(r)["M2"] for r in routed),
        prompt_matches=sum(paired),prompt_pairs=len(paired),tool_calls=sum(tools.values()),
        used_tools=sum(bool((r.get("investigator") or {}).get("trace")) for r in rows),
        seconds=round(sum(seconds),2),median_seconds=round(median(seconds),2),
        known_calls=len(used),calls=sum(r.get("api_calls") or 0 for r in rows),
        known_tokens=sum(u["total_tokens"] for u in used),
        peak_input=max((u["input_tokens"] for u in used),default=None),
        measured_usd=round(sum(seconds)*hourly/3600,3),
        estimated_300_usd=round(mean(seconds)*300*hourly/3600,2),
        role_errors=json.dumps(errors),tools=json.dumps(tools))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start",required=True)
    parser.add_argument("--stop")
    parser.add_argument("--hourly",type=float,default=2.69)
    parser.add_argument("--llama-hourly",type=float,help="Override hourly cost for the Llama pod")
    parser.add_argument("--output",type=Path,default=ROOT/"results/raw/pilot-summary.csv")
    args = parser.parse_args()
    runs = collect(ROOT/"results/raw/workflow",args.start,args.stop)
    if not runs:
        parser.error("No matching live runs")
    table = []
    for model,radius in sorted({k[:2] for k in runs}):
        group = [r for k,rows in runs.items() if k[:2]==(model,radius) for r in rows]
        rate = args.llama_hourly if model=="llama" and args.llama_hourly is not None else args.hourly
        summary = summarize(group,rate)
        summary["hourly_usd"] = rate
        for prompt in PROMPTS:
            summary[f"run_{prompt}"] = runs[model,radius,prompt][0]["run"]
        table.append(summary)
        print(model,radius,summary["valid"],summary["valid_m4"],summary["seconds"],summary["role_errors"])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=table[0])
        writer.writeheader()
        writer.writerows(table)


if __name__=="__main__":
    main()

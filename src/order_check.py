"""Reverse only the two patch positions. Reuse the frozen original pilot."""
import argparse
import json

from benchmark import ROOT
from chat_policy import ChatPolicy, PROMPTS
from experiment import run
from model_files import PROFILES, served_name
from model_pilot import LocalChat, check_server
from pilot_summary import collect, TASKS

NORMALIZE = {"A":"B", "B":"A", "Denk":"Denk"}
METHODS = ("M1","M2","M3","M4","M6")


def compare(reference, rows):
    if set(reference) != TASKS or len(rows) != len(TASKS) or {r["id"] for r in rows} != TASKS:
        raise ValueError("Expected five unique pairs")
    if len({r["simulated"] for r in rows}) != 1:
        raise ValueError("Cannot mix simulated and live results")
    stats = {m:dict(valid=0, same_patch_or_tie=0, same_position=0, tie_switch=0,
                    first_ab=0, first_ba=0) for m in METHODS}
    for r in rows:
        a = reference[r["id"]]
        if (r.get("presentation") != "BA" or r.get("original_sha256") != a["input_sha256"]
                or r.get("reference_run") != a["run"] or r.get("input_sha256")==a["input_sha256"]
                or r.get("error") or a.get("error")):
            raise ValueError(f"Unmatched or failed task {r['id']}")
        for key in ("policy","revision","prompt","generation","radius","mode","context"):
            if r[key] != a[key]:
                raise ValueError(f"Different {key}")
        if not r["simulated"] and r["response_protocol"] != a["response_protocol"]:
            raise ValueError("Protocol changed")
        for m in METHODS:
            if r["simulated"] and m != "M1":
                continue
            x,y = a["methods"].get(m), r["methods"].get(m)
            if x not in NORMALIZE or y not in NORMALIZE:
                continue
            s = stats[m]
            s["valid"] += 1
            s["first_ab"] += x == "A"
            s["first_ba"] += y == "A"
            if x == NORMALIZE[y]:
                s["same_patch_or_tie"] += 1
            elif x == y:
                s["same_position"] += 1
            else:
                s["tie_switch"] += 1
    if stats["M1"]["same_patch_or_tie"] != len(rows):
        raise ValueError("Static preference changed on reversal")
    return {"M1":stats["M1"]} if rows[0]["simulated"] else stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="devstral")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--prompt", choices=PROMPTS)
    args = parser.parse_args()
    runs = collect(ROOT/"results/raw/workflow","20261216T214329801885Z","20261219T180647101782Z")
    model = served_name(args.profile)
    if args.live:
        check_server(model,args.port)
    for prompt in PROMPTS:
        if args.prompt and prompt != args.prompt:
            continue
        ref = {r["id"]:r for r in runs[args.profile,15,prompt]}
        if args.live:
            for path in (ROOT/"results/raw/order-check").glob("*/runs.jsonl"):
                for line in path.read_text(encoding="utf8").splitlines():
                    prev = json.loads(line)
                    if not prev["simulated"] and prev["policy"]==model and prev["prompt"]==prompt:
                        raise SystemExit(f"Existing live order check. Inspect {path} before repeating.")
        client = LocalChat(model,args.port,625,args.live,temperature=0.2)
        folder = run(None,True,policy_factory=lambda:ChatPolicy(lambda:client,prompt),
                     model=model,revision=PROFILES[args.profile]["revision"],prompt=prompt,
                     radius=15,generation=client.settings(),simulated=not args.live,
                     reverse_reference=ref)
        rows = [json.loads(line) for line in (folder/"runs.jsonl").read_text(encoding="utf8").splitlines()]
        summary = dict(profile=args.profile,prompt=prompt,simulated=not args.live,
                       pairs=len(rows),reference=rows[0]["reference_run"],methods=compare(ref,rows))
        (folder/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
        print(summary)


if __name__=="__main__":
    main()

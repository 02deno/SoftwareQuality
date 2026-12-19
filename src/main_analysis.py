"""Read completed runs. Human data is optional and never loaded by the runner."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import random
from statistics import mean, median

from benchmark import ROOT
from experiment import random_routes
from main_inputs import pairs
from main_run import PLAN, ROLES, cells, atomic
from model_files import PROFILES
from model_pilot import LocalChat
from ordinal_analysis import FIELDS, analyze_ordinal, human_summary, read_score
from workflow import CHOICES, route


def ratio(a,b):
    return a/b if b else None


def references(rows,batch):
    votes = defaultdict(list)
    ratings = {field:defaultdict(list) for field in FIELDS}
    seen = set()
    submitted = 0
    for r in rows:
        if r["batch"]!=batch or r["pool"]!="S" or not r["person"]:
            continue
        p = r["payload"]
        if not p.get("consent"):
            continue
        for item in p["records"]:
            task = item["task"]
            identity = (r["person"],task)
            if identity in seen:
                raise ValueError("Duplicate participant/task")
            seen.add(identity)
            submitted += 1
            for field in FIELDS:
                score = read_score(item["shown"].get(field),item["flip"])
                if score is not None:
                    ratings[field][task].append(score)
            choice = item["shown"]["choice"]
            if choice=="?":
                continue
            if choice not in CHOICES:
                raise ValueError("Unexpected choice")
            if item["flip"]:
                choice = {"A":"B","B":"A"}.get(choice,choice)
            votes[task].append(choice)
    if not submitted:
        raise ValueError("No submitted main responses for selected batch")
    paired = {k:v for k,v in votes.items() if len(v)>=2}
    gold = {k:v[0] for k,v in paired.items() if len(set(v))==1}
    agreements = [a==b for values in paired.values() for a,b in combinations(values,2)]
    totals = Counter(x for values in paired.values() for x in values)
    n = sum(totals.values())
    observed = sum(sum(a!=b for a,b in combinations(v,2))*2/(len(v)-1) for v in paired.values())
    expected = sum(c*(n-c) for c in totals.values())/(n-1) if n>1 else 0
    summary = dict(submitted=submitted,valid=sum(map(len,votes.values())),paired=len(paired),
                     consensus=len(gold),support=dict(Counter(gold.values())),
                     raw_agreement=mean(agreements) if agreements else None,
                     nominal_alpha=1-observed/expected if expected else None)
    summary["ordinal"] = {field:human_summary(data) for field,data in ratings.items()}
    return gold,summary,ratings


def consensus(rows,batch):
    return references(rows,batch)[:2]


def interval(values):
    values = sorted(values)
    return [values[int(q*(len(values)-1))] for q in (.025,.975)]


def bootstrap(scores,clusters):
    grouped = defaultdict(list)
    for task,score in scores.items():
        grouped[clusters[task]].append(score)
    if len(grouped)<2:
        return None
    units = [(sum(v),len(v)) for v in grouped.values()]
    rng = random.Random(625)
    def draw():
        sample = rng.choices(units,k=len(units))
        return sum(x for x,_ in sample)/sum(n for _,n in sample)
    return interval([draw() for _ in range(PLAN["bootstrap"])])


def usage(role):
    calls = role.get("usage",[])
    if not calls or not all(calls):
        return None
    return sum(u["total_tokens"] for u in calls)


def route_outcomes(rows,gold):
    """Compare both available role decisions, including the unselected M3."""
    groups = defaultdict(list)
    for row in rows:
        m = row["methods"]
        groups[route(m["M1"],m["M2"])].append(row)
    output = {}
    for reason,group in groups.items():
        labeled = [r for r in group if r["id"] in gold]
        changes = [int(r["methods"]["M3"] == gold[r["id"]]) -
                   int(r["methods"]["M2"] == gold[r["id"]]) for r in labeled]
        output[reason] = dict(
            units=len(group), routed=sum(r["escalated"] for r in group),
            investigator_used_tools=sum(bool(r["investigator"]["trace"]) for r in group),
            invalid_investigator=sum(r["methods"]["M3"] is None for r in group),
            labeled_units=len(labeled), labeled_tasks=len({r["id"] for r in labeled}),
            fixed=changes.count(1), broken=changes.count(-1),
            delta_m3_m2=mean(changes) if changes else None)
    return output


def analyze(rows,gold):
    groups = defaultdict(list)
    for r in rows:
        groups[r["prompt"],r["seed"]].append(r)
    labeled = [r for r in rows if r["id"] in gold]
    n = len(labeled)
    tasks = {r["id"]:r["repo"] for r in labeled}
    errors = Counter(e for r in rows for e in r["role_errors"].values())
    results = {}
    for method in ("M1","M2","M3","M4","M6"):
        values = [r["methods"][method] for r in rows]
        roles = []
        for row in rows:
            if method in ("M2","M4","M6"):
                roles.append(row["reviewer"])
            if method=="M3" or (method=="M4" and row["escalated"]):
                roles.append(row["investigator"])
            if method=="M6" and row["escalated"]:
                roles.append(row["no_tools"])
        cost = [usage(role) for role in roles]
        results[method] = dict(accuracy=ratio(sum(r["methods"][method]==gold[r["id"]] for r in labeled),n),
            invalid=values.count(None),tokens=sum(cost) if None not in cost else None,
            role_ms=sum(x["ms"] for x in roles),tools=sum(len(x["trace"]) for x in roles))
        for fixed,field in (("prompt","repeat_disagreement"),("seed","prompt_disagreement")):
            buckets = defaultdict(list)
            for row in rows:
                choice = row["methods"][method]
                if choice is not None:
                    buckets[row["id"],row[fixed]].append(choice)
            flips = [a!=b for choices in buckets.values() for a,b in combinations(choices,2)]
            results[method][field] = mean(flips) if flips else None
        for label in CHOICES:
            predicted = sum(r["methods"][method]==label for r in labeled)
            support = sum(gold[r["id"]]==label for r in labeled)
            hit = sum(r["methods"][method]==label==gold[r["id"]] for r in labeled)
            results[method][label] = dict(tasks=sum(c==label for c in gold.values()),
                                          precision=ratio(hit,predicted),recall=ratio(hit,support),
                                          f1=ratio(2*hit,predicted+support))
    draws = PLAN["m5_draws"]
    correct = [0]*draws
    missing = [0]*draws
    comparisons = defaultdict(float)
    token_totals = [results["M2"]["tokens"]]*draws
    routed = sum(r["escalated"] for r in rows)
    expected_ms = results["M2"]["role_ms"]
    expected_tools = 0
    for i,(_,group) in enumerate(sorted(groups.items())):
        price = {r["id"]:usage(r["investigator"]) for r in group}
        fraction = mean(r["escalated"] for r in group)
        expected_ms += fraction*sum(r["investigator"]["ms"] for r in group)
        expected_tools += fraction*sum(len(r["investigator"]["trace"]) for r in group)
        for row in group:
            t = row["id"]
            if t in gold:
                m = row["methods"]
                comparisons[t] += ((1-fraction)*(m["M2"]==gold[t])+fraction*(m["M3"]==gold[t]))/len(groups)
        for j,s in enumerate(random_routes(group,seed=625+i,draws=draws)):
            correct[j] += sum(v==gold[k] for k,v in s["decisions"].items() if k in gold)
            missing[j] += sum(v is None for v in s["decisions"].values())
            if token_totals[j] is not None:
                extra = [price[k] for k in s["investigated"]]
                token_totals[j] = token_totals[j]+sum(extra) if None not in extra else None
    results["M5"] = dict(accuracy=mean(comparisons.values()) if n else None,
        role_ms=expected_ms,tools=expected_tools,
        random_95=interval([x/n for x in correct]) if n else None,
        invalid=mean(missing),tokens=mean(token_totals) if None not in token_totals else None)
    contrasts = {}
    for other in ("M2","M3","M5","M6"):
        diffs = defaultdict(list)
        for row in labeled:
            t,m = row["id"],row["methods"]
            comparator = comparisons[t] if other=="M5" else int(m[other]==gold[t])
            diffs[t].append(int(m["M4"]==gold[t])-comparator)
        if not diffs:
            continue
        scores = {t:mean(v) for t,v in diffs.items()}
        contrast = dict(delta=mean(scores.values()),task_ci=bootstrap(scores,{t:t for t in tasks}),
                        repo_ci=bootstrap(scores,tasks))
        if other!="M5":
            contrast.update(fixed=sum(v>0 for vs in diffs.values() for v in vs),
                            broken=sum(v<0 for vs in diffs.values() for v in vs))
        contrasts["M4-"+other] = contrast
    routed_rows = [r for r in labeled if r["escalated"]]
    if routed_rows:
        diffs = [int(r["methods"]["M4"]==gold[r["id"]])-int(r["methods"]["M6"]==gold[r["id"]])
                 for r in routed_rows]
        contrasts["M4-M6_routed"] = dict(units=len(diffs),delta=mean(diffs),
                                         fixed=diffs.count(1),broken=diffs.count(-1))
    return dict(units=len(rows),labeled_tasks=len(tasks),escalated=routed,
        median_unit_ms=median(r["total_ms"] for r in rows),role_errors=dict(errors),
        methods=results,comparisons=contrasts,route_outcomes=route_outcomes(rows,gold))


def check_settings(row):
    expected = LocalChat("check",0,row["seed"],False,temperature=PLAN["temperature"]).settings()
    if row["generation"] != expected or row["radius"] != PLAN["radius"]:
        raise ValueError("Generation or radius mismatch")


def load(folder):
    meta = json.loads((folder/"manifest.json").read_bytes())
    if meta["plan"]!=PLAN or meta["profile"]!=PROFILES[meta["key"]]:
        raise ValueError("Plan mismatch")
    rows = []
    for pair in pairs():
        for path,prompt,seed in cells(folder,pair["id"]):
            r = json.loads(path.read_bytes())
            check_settings(r)
            if (r["id"],r["prompt"],r["seed"],r["simulated"],r["policy"],r["revision"]) != (
                pair["id"],prompt,seed,meta["simulated"],meta["key"],meta["profile"]["revision"]):
                raise ValueError(f"Invalid checkpoint {path}")
            rows.append(r)
    return meta,rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders",type=Path,nargs="+")
    parser.add_argument("--backup",type=Path)
    parser.add_argument("--batch")
    parser.add_argument("--out",type=Path,default=ROOT/"results/raw/main-v1/summary.json")
    args = parser.parse_args()
    if bool(args.backup)!=bool(args.batch):
        parser.error("Specify both --backup and --batch")
    gold,reference,ratings = {},None,None
    output = {}
    baseline = None
    for folder in args.folders:
        meta,rows = load(folder)
        fingerprints = (meta["simulated"],meta["inputs"],meta["code"],[r["input_sha256"] for r in rows])
        if baseline is not None and fingerprints!=baseline:
            parser.error("Unmatched runs")
        baseline = fingerprints
        if args.backup and not reference:
            if meta["simulated"]:
                parser.error("Synthetic runs cannot be scored against participants")
            backup = json.loads(args.backup.read_bytes())
            if backup["format"]!="blg625-v1":
                parser.error("Unexpected backup")
            gold,reference,ratings = references(backup["rows"],args.batch)
        output[meta["key"]] = analyze(rows,gold)
        if ratings is not None:
            output[meta["key"]]["ordinal"] = analyze_ordinal(rows,ratings,PLAN)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    atomic(args.out,dict(simulated=baseline[0],human=reference,models=output))
    print(args.out)


if __name__=="__main__":
    main()

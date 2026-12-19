"""Shared blinded pilot runner. The standalone CLI always uses the offline policy."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import random
import warnings
from time import perf_counter

from langsmith import tracing_context

from benchmark import CACHE_ONLY, ROOT, load_benchmark
from offline import OfflinePolicy
from prompts import issue_for
from report import MANIFEST, replay
from repository import Review, snapshot
from workflow import append_record, evaluate


def random_routes(records, seed=625, draws=1000):
    """M5 reuses already computed role decisions for one prompt and repetition."""
    population = sorted(r["id"] for r in records)
    if len(population) != len(set(population)) or any("M3" not in r["methods"] for r in records):
        raise ValueError("M5 requires both roles for each unique input")
    count = sum(r["escalated"] for r in records)
    rng = random.Random(seed)
    for _ in range(draws):
        selected = set(rng.sample(population, count))
        yield dict(investigated=sorted(selected),
                   decisions={r["id"]:r["methods"]["M3" if r["id"] in selected else "M2"]
                              for r in records})


def citation_group(limit):
    if limit not in (2048,4096):
        raise ValueError("Unexpected citation token limit")
    return "citation-v2" if limit==2048 else "citation-v2-4096"


def run(pilot=None, experiment=False, *, policy_factory=OfflinePolicy, radius=None,
        model="offline-v1", prompt=None, simulated=True, repeat=1, revision=None,
        generation=None, reverse_reference=None, citation_trial=False):
    if citation_trial and (reverse_reference is not None or pilot != "P01"):
        raise ValueError("Citation trial is limited to original P01")
    token = CACHE_ONLY.set(True)
    try:
        pairs = json.loads(MANIFEST.read_text(encoding="utf8"))["matches"]
        pairs = [p for p in pairs if p["id"].startswith("P") and (not pilot or p["id"] == pilot)]
        if len(pairs) != (1 if pilot else 5):
            raise ValueError("Incomplete or duplicate pilot set")
        tasks = load_benchmark()
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        group = "order-check" if reverse_reference is not None else "workflow"
        if citation_trial:
            group = citation_group(generation["max_tokens"])
        folder = ROOT/"results"/"raw"/group/stamp
        folder.mkdir(parents=True)
        records = []
        with (folder/"runs.jsonl").open("x",encoding="utf8") as stream:
            for p in pairs:
                started = perf_counter()
                task = tasks[p["task"]]
                row = dict(id=p["id"], run=stamp, policy=model, simulated=simulated,
                           prompt=prompt, radius=radius, repeat=repeat, revision=revision,
                           generation=generation, response_protocol="visible-lines-v1" if not simulated else "simulation",
                           context="full" if radius is None else "ast-v1",
                           mode="experiment" if experiment else "selective",
                           path=p["path"], commit=p["base_commit"], api_calls=0, tokens=0, usd=0)
                if citation_trial:
                    row["response_protocol"] = "citation-v2"
                try:
                    texts = replay(p, task)
                    issue = issue_for(p,task)
                    if reverse_reference is not None:
                        original = sha256(json.dumps([issue,*texts]).encode()).hexdigest()
                        if original != reverse_reference[p["id"]]["input_sha256"]:
                            raise ValueError("Pilot input changed before order check")
                        row.update(presentation="BA", original_sha256=original,
                                   reference_run=reverse_reference[p["id"]]["run"])
                        texts = [texts[0],texts[2],texts[1]]
                    row["input_sha256"] = sha256(json.dumps([issue,*texts]).encode()).hexdigest()
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always", SyntaxWarning)
                        review = Review(snapshot(p),p["path"],texts)
                    row["warnings"] = sorted({f"{w.filename}:{w.lineno} {w.message}" for w in caught})
                    row["index_ms"] = round((perf_counter()-started)*1000,3)
                    row["skipped_files"] = {k:g.skipped for k,g in review.graphs.items()}
                    if not simulated:
                        row.update(api_calls=None,tokens=None,usd=None)
                    with tracing_context(enabled=False):
                        row.update(evaluate(review,issue,policy_factory(),experiment,radius=radius))
                    usage = [u for k in ("reviewer","investigator","no_tools")
                             for u in (row.get(k) or {}).get("usage",[])]
                    if not simulated:
                        row["api_calls"] = len(usage)
                        if usage and all(usage):
                            row["tokens"] = sum(u["total_tokens"] for u in usage)
                    row["role_errors"] = {key:row[key]["error"]
                                          for key in ("reviewer","investigator","no_tools")
                                          if row[key] and row[key]["error"]}
                except Exception as exc:
                    row.update(error=f"{type(exc).__name__}: {exc}",final=None)
                row["total_ms"] = round((perf_counter()-started)*1000,3)
                append_record(stream,row)
                records.append(row)
                calls = len((row.get("investigator") or {}).get("trace",[]))
                print(p["id"],row.get("route","failed"),calls,"tools",
                      "M6 control" if row.get("no_tools") else "",
                      row.get("error") or row.get("role_errors") or "OK",flush=True)
        failures = [r["id"] for r in records if r.get("error") or r.get("role_errors")]
        if experiment and not failures:
            with (folder/"m5.jsonl").open("x",encoding="utf8") as out:
                for n, sample in enumerate(random_routes(records),1):
                    append_record(out,dict(draw=n,seed=625,simulated=simulated,**sample))
        print(model, prompt, radius, "simulated" if simulated else "live", folder.relative_to(ROOT))
        if failures and reverse_reference is None:
            raise SystemExit("Failed pilot(s): "+", ".join(failures))
        return folder
    finally:
        CACHE_ONLY.reset(token)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot",choices=[f"P{i:02}" for i in range(1,6)])
    parser.add_argument("--experiment",action="store_true",help="Run M1–M6 including the tool-free control")
    args = parser.parse_args()
    run(args.pilot,args.experiment)

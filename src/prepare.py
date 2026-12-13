"""Validate matching candidates and produce a reproducible, private sampling manifest."""
import argparse
import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from benchmark import ROOT, RUNS, TASKS, load_benchmark
from pairs import SEED, digest, options, order, source, verified_candidates

MANIFEST = ROOT / "data" / "sample.json"


def review_flags(issue):
    """Flag text for manual blinding before any main-sample rating or LLM call."""
    checks = {"inline_diff": r"diff --git|^@@ -",
              "solution_hint": r"proposed (solution|fix)|^#+ solution\b",
              "commit_or_pr": r"github\.com/[^/\s]+/[^/\s]+/(?:pull|commit)/",
              "markup": r"</?think>"}
    return [label for label, pattern in checks.items() if re.search(pattern, issue, re.I | re.M)]


def match(edges):
    """Maximum bipartite matching; a task and a (repository, path) can each occur only once."""
    occupied = {}

    def augment(task, visited):
        for unit in sorted(edges[task], key=lambda u: order(task, u)):
            if unit in visited:
                continue
            visited.add(unit)
            if unit not in occupied or augment(occupied[unit], visited):
                occupied[unit] = task
                return True
        return False

    for task in sorted(edges, key=lambda t: order("task", t)):
        augment(task, set())
    return {task: unit for unit, task in occupied.items()}


def check_edge(job):
    task_id, task, path, candidates = job
    rejected = []
    tried = []
    try:
        for curr in verified_candidates(task, path, candidates, rejected):
            for prev in tried:
                if (prev[0]["canonical_model"] == curr[0]["canonical_model"]
                        or prev[1] == curr[1] or prev[3] == curr[3]):
                    continue
                chosen = []
                for row, _, result_hash, _ in sorted((prev, curr),
                                                      key=lambda v: order("ab", v[0]["trajectory_id"])):
                    chosen.append({**{k: v for k, v in row.items() if k != "model_patch"},
                                   "patch_sha256": digest(row["model_patch"].encode()),
                                   "file_sha256": result_hash})
                repo, rev = task["repo"], task["base_commit"]
                pair = dict(task=task_id, repo=repo, base_commit=rev, path=path,
                            base_sha256=digest(source(repo, rev, path)), candidates=chosen)
                return pair, rejected
            tried.append(curr)
    except (OSError, SyntaxError, ValueError, subprocess.TimeoutExpired) as exc:
        rejected.append((task_id, str(exc).splitlines()[0][:160]))
    return None, rejected


def prepare(tasks, limit, first):
    jobs = []
    for key in sorted(tasks, key=lambda t: order("task", t)):
        task = tasks[key]
        for path, candidates in sorted(options(task, limit).items()):
            jobs.append((key, task, path, candidates))
    if first:
        jobs = jobs[:1]
    edges, errors = {}, []
    print(f"{len(jobs)} görev ve dosya eşleşmesi denetleniyor.", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i, (job, (pair, failures)) in enumerate(zip(jobs, pool.map(check_edge, jobs)), 1):
            task, info, path, _ = job
            if pair:
                edges.setdefault(task, {})[(info["repo"], path)] = pair
            else:
                failures.append((task, f"No distinct valid pair for {path}"))
            errors.extend(failures)
            if i % 10 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    selected = match(edges)
    sample = []
    for index, key in enumerate(sorted(selected, key=lambda t: order("task", t))):
        prefix, start = ("P", 0) if index < 5 else ("S", 5) if index < 55 else ("R", 55)
        sample.append({"id": f"{prefix}{index-start+1:02d}",
                       "review": review_flags(tasks[key]["problem_statement"]),
                       **edges[key][selected[key]]})
    log = dict(runs_revision=RUNS, tasks_revision=TASKS, seed=SEED, max_lines=limit,
               edges_checked=len(jobs), verified_edges=sum(len(v) for v in edges.values()),
               matches=sample, rejected=errors)
    print("Eşleşmeler", len(sample), "proje", len({row["repo"] for row in sample}),
          "elenme nedenleri", Counter(msg for _, msg in errors).most_common(4))
    if not sample:
        raise SystemExit("Uygun çift bulunamadı.")
    print("İlk pilot", sample[0]["task"], sample[0]["path"])
    return log


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", action="store_true", help="Check the first pilot only.")
    parser.add_argument("--max-lines", type=int, default=120, help="0 disables the line limit.")
    args = parser.parse_args()
    if args.max_lines < 0:
        parser.error("--max-lines must be non-negative")
    audit = prepare(load_benchmark(), args.max_lines, args.first)
    target = MANIFEST.with_name("pilot.json") if args.first else MANIFEST
    if not args.first and len(audit["matches"]) < 55:
        target = MANIFEST.parent / ".cache" / "incomplete.json"
    if args.first and MANIFEST.exists():
        saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if saved["matches"][0] == audit["matches"][0]:
            print("İlk pilot kayıtlı örneklemle eşleşti.")
            raise SystemExit(0)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(target)
    print(target.relative_to(ROOT))
    if target.name == "incomplete.json":
        raise SystemExit("55 çift doğrulanamadı. Önce elenme nedenlerini incele.")

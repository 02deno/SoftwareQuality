"""Local module metrics and read-only call graph for the pilot. No model requests."""
import ast
import json
from collections import Counter
from copy import deepcopy
from functools import cache

from cognitive_complexity.api import get_cognitive_complexity
from radon.raw import analyze
from radon.visitors import ComplexityVisitor

from benchmark import ROOT, load_benchmark
from prepare import MANIFEST
from report import replay

FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTION, ast.ClassDef)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith,
          ast.Try, ast.TryStar, ast.ExceptHandler, ast.Match)


class LocalBody(ast.NodeTransformer):
    # Nested definitions are measured independently.
    def visit_FunctionDef(self, node):
        return ast.copy_location(ast.Pass(), node)

    visit_AsyncFunctionDef = visit_ClassDef = visit_FunctionDef


def depth(node):
    return int(isinstance(node, BLOCKS)) + max(
        (depth(child) for child in ast.iter_child_nodes(node)), default=0)


def inspect_module(text):
    tree = ast.parse(text)
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}

    @cache
    def scope(node):
        while node in parent:
            node = parent[node]
            if isinstance(node, SCOPES):
                return node

    @cache
    def name(node):
        return (name(scope(node)) + "." if scope(node) else "") + node.name

    defs = [n for n in ast.walk(tree) if isinstance(n, FUNCTION)]
    counts = Counter(name(n) for n in defs)
    unique = {name(n) for n in defs if counts[name(n)] == 1}
    metrics = dict(cc=0, cognitive=0, nesting=0, lloc=analyze(text).lloc)
    functions, edges, unknown = {}, [], []
    for fn in defs:
        ident = name(fn)
        if ident not in unique:
            ident += "@" + str(fn.lineno)
        body = LocalBody().generic_visit(deepcopy(fn))
        metrics["cc"] += ComplexityVisitor.from_ast(body).functions[0].complexity
        metrics["cognitive"] += get_cognitive_complexity(body)
        metrics["nesting"] = max(metrics["nesting"], depth(body))
        functions[ident] = [fn.lineno, fn.end_lineno]
        owner = scope(fn)
        for call in ast.walk(body):
            if not isinstance(call, ast.Call):
                continue
            target = call.func
            dest = None
            if isinstance(target, ast.Name):
                local = name(fn) + "." + target.id
                dest = local if local in unique else target.id
            elif (isinstance(target, ast.Attribute) and isinstance(owner, ast.ClassDef)
                  and isinstance(target.value, ast.Name) and target.value.id in ("self", "cls")):
                dest = name(owner) + "." + target.attr
            if dest in unique:
                edges.append([ident, dest, call.lineno])
            else:
                unknown.append([ident, call.lineno])
    return dict(metrics=metrics, functions=functions, edges=edges, unresolved=unknown)


def compare(texts):
    versions = {key: inspect_module(text) for key, text in zip(("base", "A", "B"), texts, strict=True)}
    base = versions["base"]["metrics"]
    delta = {k: {m: versions[k]["metrics"][m] - base[m] for m in base} for k in ("A", "B")}
    votes = {}
    for m in base:
        a, b = delta["A"][m], delta["B"][m]
        votes[m] = "A" if a < b else "B" if b < a else "Denk"
    count = Counter(votes.values())
    preference = "Denk" if count["A"] == count["B"] else ("A" if count["A"] > count["B"] else "B")
    return dict(versions=versions, delta=delta, votes=votes, preference=preference)


if __name__ == "__main__":
    tasks = load_benchmark()
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))["matches"]
    results = {p["id"]: compare(replay(p, tasks[p["task"]])) for p in rows if p["id"].startswith("P")}
    path = ROOT / "data" / ".cache" / "pilot-analysis.json"
    path.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    print(f"{len(results)} pilot için metrikler ve modül içi çağrı grafı hazır.")

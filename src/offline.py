"""A deterministic test policy, not an LLM or a validated quality measure."""
import ast
from collections import Counter
from difflib import SequenceMatcher

from repository import module


def functions(source, path):
    tree = ast.parse(source)
    found = {}
    for scope in [tree]+[n for n in tree.body if isinstance(n, ast.ClassDef)]:
        prefix = module(path) + ("."+scope.name if scope is not tree else "")
        for node in scope.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix+"."+node.name
                if any(ast.unparse(d).split(".")[-1] == "overload" for d in node.decorator_list):
                    continue
                found[name] = node if name not in found else None
    return {k:v for k,v in found.items() if v is not None}


def inspect(source, path, base):
    funcs = functions(source, path)
    changed = {k:f for k,f in funcs.items() if k not in base or ast.dump(f) != ast.dump(base[k])}
    new = [k for k in changed if k not in base]
    # Prefer a new helper, otherwise inspect a modified entry point.
    focus = next(iter(new or changed), None)
    tests = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.If, ast.While, ast.IfExp))]
    predicates = Counter(ast.dump(n.test) for n in tests)
    repeated = sum(n-1 for n in predicates.values())
    negative = sum(isinstance(n.test, ast.UnaryOp) and isinstance(n.test.op, ast.Not) for n in tests)
    return dict(focus=focus, new=bool(new), funcs=funcs, repeated=repeated, negative=negative)


def request(version, name, **args):
    return {"version":version, "tool":name, "args":args}


def next_request(version, info, path, events):
    focus = info["focus"]
    if not events:
        if not focus:
            return request(version, "get_changed_blocks")
        name = "get_callers" if info["new"] else "get_callees"
        return request(version, name, symbol=focus)
    previous = events[0]
    if previous["tool"] == "get_changed_blocks":
        return request(version, "get_dependencies", path=path)
    neighbor = next((name for name, _ in previous["result"] if name != focus), None)
    if neighbor:
        return request(version, "get_function_source", symbol=neighbor)
    other = "get_callees" if previous["tool"] == "get_callers" else "get_callers"
    return request(version, other, symbol=focus)


def evidence(version, path, sources, info):
    lines = sources[version].splitlines()
    base = sources["base"].splitlines()
    changes = [i for op, _, _, lo, hi in SequenceMatcher(None,base,lines,autojunk=False).get_opcodes()
               if op != "equal" for i in range(lo,hi) if lines[i].strip()]
    focus = info["focus"]
    if focus:
        fn = info["funcs"][focus]
        changes.sort(key=lambda i:not fn.lineno <= i+1 <= fn.end_lineno)
    if not changes:
        # A deletion may have no replacement line. Cite the removed source.
        for op, lo, hi, _, _ in SequenceMatcher(None,base,lines,autojunk=False).get_opcodes():
            if op == "delete":
                for i in range(lo,hi):
                    if base[i].strip():
                        return dict(version="base", path=path, line=i+1, quote=base[i].strip())
        raise ValueError("No changed source to cite")
    i = changes[0]
    return dict(version=version, path=path, line=i+1, quote=lines[i].strip())


class OfflinePolicy:
    def __init__(self):
        self.info = {}

    def __call__(self, *, role, issue, path, sources, tools, history):
        if not history:
            base = functions(sources["base"], path)
            self.info = {v:inspect(sources[v], path, base) for v in ("A","B")}
        by_version = {v:[e for e in history if e["version"] == v] for v in self.info}
        if role == "investigator" and tools:
            version = min(by_version,key=lambda v:len(by_version[v]))
            return next_request(version,self.info[version],path,by_version[version])

        def reuse(v):
            callers = {name for e in by_version[v] if e["tool"] == "get_callers"
                       for name, _ in e["result"] if name != self.info[v]["focus"]}
            # Require the retrieved caller's source to contain a resolved call site.
            confirmed = False
            for e in by_version[v]:
                if e["tool"] == "get_function_source" and e["args"]["symbol"] in callers:
                    src = e["result"]
                    lines = src["code"].splitlines()
                    for caller, line in by_version[v][0]["result"]:
                        if caller == e["args"]["symbol"] and src["start"] <= line <= src["end"]:
                            confirmed |= self.info[v]["focus"].split(".")[-1] in lines[line-src["start"]]
            return int(self.info[v]["new"] and len(callers) >= 2 and confirmed)

        def score(a,b):
            return max(-2,min(2,a-b))

        a,b = self.info["A"],self.info["B"]
        clarity = score(a["negative"],b["negative"])
        change = score(a["repeated"]-reuse("A"),b["repeated"]-reuse("B"))
        # Do not add ordinal scores. Conflicting signs are inconclusive in this fixture.
        signs = {1 if x > 0 else -1 for x in (clarity,change) if x}
        choice = "A" if signs == {-1} else "B" if signs == {1} else "Denk"
        reason = (f"Test kuralı. Olumsuz koşul sayıları A {a['negative']}, B {b['negative']}. "
                  f"Tekrarlanan koşullar A {a['repeated']}, B {b['repeated']}.")
        if history:
            reason += f" En az iki çağıranı görülen yeni yardımcı A {reuse('A')}, B {reuse('B')}."
        return dict(choice=choice, clarity=clarity, change=change, reason=reason,
                    evidence=[evidence(v,path,sources,self.info[v]) for v in ("A","B")])

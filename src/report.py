"""Build an offline, anonymous three-way code viewer for the five pilot tasks."""
import json
from difflib import SequenceMatcher
from itertools import zip_longest
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from benchmark import ROOT, load_benchmark
from pairs import apply_patch, decode, digest, inspect_patch, source
from prepare import MANIFEST
from prompts import issue_for


def replay(pair, task):
    """Rebuild the files and check the manifest without importing third-party code."""
    repo, rev, path = pair["repo"], pair["base_commit"], pair["path"]
    if (repo, rev) != (task["repo"], task["base_commit"]):
        raise ValueError("Wrong base revision")
    base = source(repo, rev, path)
    runs = {r["trajectory_id"]: r for r in task["runs"]}
    if digest(base) != pair["base_sha256"]:
        raise ValueError("Base file hash mismatch")
    files = [base]
    for candidate in pair["candidates"]:
        run = runs[candidate["trajectory_id"]]
        patch = run["model_patch"]
        if run["resolved"] != 1 or digest(patch.encode()) != candidate["patch_sha256"]:
            raise ValueError("Patch mismatch")
        focus, _, required = inspect_patch(patch)
        if focus != path:
            raise ValueError("Unexpected module")
        inputs = {p: source(repo, rev, p) for p in required}
        result = apply_patch(patch, inputs, path)
        if digest(result) != candidate["file_sha256"]:
            raise ValueError("Patched file hash mismatch")
        files.append(result)
    return [decode(data) for data in files]


def align(base, other):
    """Map each base line to its replacement and record insertions before each line."""
    added = [[] for _ in range(len(base) + 1)]
    mapped = [None] * len(base)
    for _, i, end, j, stop in SequenceMatcher(None, base, other, autojunk=False).get_opcodes():
        common = min(end-i, stop-j)
        mapped[i:i+common] = range(j, j+common)
        added[end].extend(range(j+common, stop))
    return mapped, added


def layout(base, a, b):
    left, extra_a = align(base, a)
    right, extra_b = align(base, b)
    for i in range(len(base) + 1):
        for ia, ib in zip_longest(extra_a[i], extra_b[i]):
            yield [None, ia, ib, True, True]
        if i < len(base):
            ia, ib = left[i], right[i]
            yield [i, ia, ib, ia is None or a[ia] != base[i], ib is None or b[ib] != base[i]]


def build_case(pair, task):
    texts = replay(pair, task)
    lines = [text.splitlines() for text in texts]
    colored = []
    for text, raw in zip(texts, lines):
        lexer = PythonLexer(stripnl=False, ensurenl=False)
        html = highlight(text, lexer, HtmlFormatter(nowrap=True)).splitlines()
        if len(html) != len(raw):
            raise ValueError("Code line count changed during highlighting")
        colored.append(html)
    return {"id": pair["id"], "repo": pair["repo"], "path": pair["path"],
            "revision": pair["base_commit"], "issue": issue_for(pair, task),
            "lines": colored, "rows": list(layout(*lines))}


def report():
    path = MANIFEST if MANIFEST.exists() else MANIFEST.with_name("pilot.json")
    sample = json.loads(path.read_text(encoding="utf-8"))
    tasks = load_benchmark()
    cases = [build_case(pair, tasks[pair["task"]]) for pair in sample["matches"]
             if pair["id"].startswith("P")]
    payload = json.dumps(cases, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    out = ROOT / "results" / "pilot.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(template.replace("__PILOT_DATA__", payload), encoding="utf-8")
    print(f"{len(cases)} pilot → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    report()

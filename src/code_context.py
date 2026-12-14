"""Comparable excerpts with original one-based line labels."""
import ast
from difflib import SequenceMatcher


def extend_scopes(source, keep):
    """Complete short scopes containing a window boundary, otherwise show headers."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return
    original = keep.copy()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        first = min([node.lineno, *(d.lineno for d in node.decorator_list)])-1
        end = node.end_lineno
        if not any(first <= i < end for i in original):
            continue
        if end-first <= 80 and not isinstance(node, ast.ClassDef):
            keep.update(range(first, end))
        else:
            keep.update(range(first, min(node.body[0].lineno-1, first+12)))
            keep.add(node.lineno-1)


def excerpts(sources, radius, *, expand=False):
    """Project both edits' base windows onto both candidates, including insertions."""
    if radius < 1:
        raise ValueError("Positive context radius required")
    lines = {v: s.splitlines() for v, s in sources.items()}
    base = lines["base"]
    ops = {v: SequenceMatcher(None, base, lines[v], autojunk=False).get_opcodes()
           for v in ("A", "B")}
    selected = set()
    for changes in ops.values():
        for tag, start, end, _, _ in changes:
            if tag != "equal":
                selected.update(range(max(0, start-radius), min(len(base), end+radius)))
    keep = {"base": selected}
    for v, changes in ops.items():
        keep[v] = set()
        for tag, start, end, left, right in changes:
            if tag == "equal":
                keep[v].update(left+i-start for i in range(start, end) if i in selected)
            else:
                keep[v].update(range(left, right))
    if expand:
        for v in keep:
            extend_scopes(sources[v], keep[v])
    return {v: "\n".join(f"{i+1} {lines[v][i]}" for i in sorted(indices))
            for v, indices in keep.items()}



def ranges(numbered):
    spans = []
    for line in numbered.split("\n") if numbered else []:
        n = int(line.partition(" ")[0])
        if spans and spans[-1][1] == n-1:
            spans[-1] = spans[-1][0], n
        else:
            spans.append((n, n))
    return spans

"""Candidate rules, source retrieval and isolated patch validation."""
import ast
import hashlib
import io
import os
import re
import subprocess
import tempfile
import tokenize
from pathlib import Path
from urllib.parse import quote

from benchmark import CACHE, PATCH_LIMIT, download

NON_CODE = {"test", "tests", "testing", "docs", "doc", "examples", "example", "fixtures",
            "vendor", "benchmarks", "benchmark", "migrations", "generated", "__pycache__"}
SEED = 625


def digest(data):
    return hashlib.sha256(data).hexdigest()


def order(*parts):
    return digest(repr((SEED, *parts)).encode())


def safe_path(path):
    return all(p not in ("", ".", "..", ".git") and not p.endswith(".")
               and not (os.name == "nt" and os.path.isreserved(p))
               and re.fullmatch(r"[\w.+@-]+", p) for p in path.lower().split("/"))


def production(path):
    *dirs, file = path.lower().split("/")
    return (not NON_CODE.intersection(dirs) and file.endswith(".py")
            and file not in {"conftest.py", "tests.py", "test.py", "setup.py"}
            and not file.startswith("test_") and not file.endswith(("_test.py", "_pb2.py")))


def inspect_patch(patch):
    """Only plain unified diffs. Exclude new/deleted production modules and mixed production edits."""
    if not patch.startswith("diff --git ") or len(patch) > PATCH_LIMIT:
        raise ValueError("unsupported diff")
    existing, targets, modules = [], [], []
    for part in re.split(r"(?m)^diff --git ", patch)[1:]:
        header, _, hunks = part.partition("\n@@ ")
        name = re.fullmatch(r"a/(\S+) b/\1", header.splitlines()[0])
        if not name or not hunks or not safe_path(name[1]) or "120000" in header.split("\n--- ")[0].split():
            raise ValueError("unsupported path or file type")
        path = name[1]
        if path.lower() in targets:
            raise ValueError("duplicate file")
        targets.append(path.lower())
        old, new = header.splitlines()[-2:]
        if old not in ("--- /dev/null", f"--- a/{path}") or new not in ("+++ /dev/null", f"+++ b/{path}"):
            raise ValueError("header mismatch")
        if old != "--- /dev/null":
            existing.append(path)
        if production(path):
            if "/dev/null" in (old + new):
                raise ValueError("new or deleted module")
            # partition() leaves the first hunk header starting with "-<line>".
            lines = tuple(line.rstrip() for line in hunks.splitlines()[1:]
                          if line.startswith(("+", "-")) and line[1:].strip()
                          and not line[1:].lstrip().startswith("#"))
            modules.append((path, lines))
        elif not NON_CODE.intersection(path.lower().split("/")) and path.lower().endswith(
                (".rs", ".go", ".c", ".cpp", ".pyx", ".ts", ".js", ".java")):
            raise ValueError("mixed production languages")
    if len(modules) != 1 or not modules[0][1]:
        raise ValueError("expected one existing Python module")
    return modules[0][0], modules[0][1], tuple(existing)


def source(repo, commit, path):
    # A GitHub owner such as "con" is valid in a URL. Only the URL hash goes on disk.
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid repo or commit")
    if repo.split("/")[1] in {".", ".."} or not safe_path(path):
        raise ValueError("invalid source path")
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{quote(path)}"
    target = CACHE / "source" / digest(url.encode())
    if not target.is_file():
        content = download(url, 5_000_000)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
            f.write(content)
        os.replace(f.name, target)
    return target.read_bytes()


def apply_patch(patch, inputs, focus):
    """Populate only touched files from the base revision. Git and AST never run project code."""
    with tempfile.TemporaryDirectory(prefix="blg625-") as folder:
        for path, data in inputs.items():
            if not safe_path(path):
                raise ValueError("invalid source path")
            target = Path(folder, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        git = ["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn"]
        for flags in (["--check"], []):
            result = subprocess.run(git + flags + ["-"], input=patch.encode(), cwd=folder,
                                    capture_output=True, timeout=15)
            if result.returncode:
                raise ValueError("git apply failed")
        return Path(folder, focus).read_bytes()


def decode(data):
    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
    return data.decode(encoding).replace("\r\n", "\n")


def structure(data):
    tree = ast.parse(decode(data))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if ast.get_docstring(node) is not None:
                node.body.pop(0)
    return digest(ast.dump(tree).encode())


def options(task, max_lines):
    groups = {}
    for run in task["runs"]:
        patch = run["model_patch"] or ""
        if not run["canonical_model"]:
            continue
        try:
            path, lines, inputs = inspect_patch(patch)
        except ValueError:
            continue
        if max_lines and len(lines) > max_lines:
            continue
        key = (run["canonical_model"], digest(patch.encode()))
        groups.setdefault(path, {}).setdefault(key, (run, lines, inputs))
    return {path: [rows[k] for k in sorted(rows, key=lambda k: order(task["repo"], path, k))]
            for path, rows in groups.items()
            if len({k[0] for k in rows}) > 1 and len({v[1] for v in rows.values()}) > 1}


def verified_candidates(task, path, candidates, rejected):
    repo, commit = task["repo"], task["base_commit"]
    base = source(repo, commit, path)
    original = structure(base)
    checked = {}
    for run, lines, inputs in candidates:
        patch = run["model_patch"]
        key = digest(patch.encode())
        if key not in checked:
            try:
                files = {p: source(repo, commit, p) for p in inputs}
                changed = apply_patch(patch, files, path)
                after = structure(changed)
                if original == after:
                    raise ValueError("unchanged AST")
                checked[key] = after, digest(changed)
            except (ValueError, SyntaxError, OSError, subprocess.TimeoutExpired) as exc:
                rejected.append((run["trajectory_id"], str(exc).splitlines()[0][:160]))
                checked[key] = None
        if checked[key] is None:
            continue
        after, output_hash = checked[key]
        yield (run, after, output_hash, lines)

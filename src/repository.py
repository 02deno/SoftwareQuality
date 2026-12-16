"""Static Python index for a pinned snapshot, with a separate overlay for each patch."""
import ast
import difflib
import re
from collections import defaultdict
from pathlib import PurePosixPath
from zipfile import ZipFile

from analysis import compare
from benchmark import CACHE, download
from pairs import decode, digest, production


def snapshot(pair):
    repo, rev = pair["repo"], pair["base_commit"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError("Invalid repository revision")
    archive = CACHE / (rev + ".zip")
    if not archive.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        limit = 350_000_000 if repo == "dagster-io/dagster" else 80_000_000
        data = download(f"https://codeload.github.com/{repo}/zip/{rev}", limit)
        tmp = archive.with_suffix(".zip.part")
        tmp.write_bytes(data)
        tmp.replace(archive)
    files = {}
    with ZipFile(archive) as z:
        for item in z.infolist():
            path = item.filename.partition("/")[2]
            if not production(path) or path.endswith("_test.py") or item.file_size > 5_000_000:
                continue
            data = z.read(item)
            if path == pair["path"] and digest(data) != pair["base_sha256"]:
                raise ValueError("Archive differs from the benchmark source")
            files[path] = decode(data)
    if pair["path"] not in files:
        raise ValueError("Missing focus module")
    return files


def module(path):
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts[0] == "src":
        parts.pop(0)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports(tree, path):
    package = module(path).split(".")
    if not path.endswith("__init__.py"):
        package.pop()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                yield (a.asname, a.name) if a.asname else (a.name.split(".")[0], a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            root = package[:len(package)+1-node.level] if node.level else []
            for a in node.names:
                if a.name != "*":
                    yield a.asname or a.name, ".".join(filter(None, [*root, node.module, a.name]))


def walk_body(node):
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            yield child
            yield from walk_body(child)


class Graph:
    def __init__(self, files):
        self.files = files
        self.nodes, self.deps, self.skipped = {}, {}, []
        self.out, self.into, self.unknown = defaultdict(list), defaultdict(list), defaultdict(list)
        calls = []
        ambiguous = set()
        for path, text in files.items():
            try:
                tree = ast.parse(text, filename=path)
            except SyntaxError:
                self.skipped.append(path)
                continue
            mod = module(path)
            aliases = dict(imports(tree, path))
            self.deps[path] = sorted(set(aliases.values()))
            for parent in [tree] + [n for n in tree.body if isinstance(n, ast.ClassDef)]:
                cls = mod + "." + parent.name if parent is not tree else ""
                attrs = {}
                for fn in parent.body:
                    if isinstance(fn, ast.FunctionDef) and fn.name == "__init__" and cls:
                        for stmt in fn.body:
                            if isinstance(stmt, (ast.Assign, ast.AnnAssign)) and isinstance(stmt.value, ast.Call):
                                target = stmt.target if isinstance(stmt, ast.AnnAssign) else stmt.targets[0]
                                if isinstance(stmt.value.func, ast.Name):
                                    name = stmt.value.func.id
                                    if name[:1].isupper():
                                        attrs[ast.unparse(target)] = aliases.get(name, mod + "." + name)
                for fn in parent.body:
                    if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if any(ast.unparse(d).split(".")[-1] == "overload" for d in fn.decorator_list):
                        continue
                    ident = (cls or mod) + "." + fn.name
                    if ident in self.nodes:
                        ambiguous.add(ident)
                    self.nodes[ident] = [path, fn.lineno, fn.end_lineno]
                    body = list(walk_body(ast.Module(body=fn.body, type_ignores=[])))
                    local = {n.arg for n in ast.iter_child_nodes(fn.args) if isinstance(n, ast.arg)}
                    local.update(n.id for n in body if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
                    for n in body:
                        if not isinstance(n, ast.Call):
                            continue
                        raw = ast.unparse(n.func)
                        head, _, tail = raw.partition(".")
                        dest = ""
                        if cls and head in ("self", "cls"):
                            prefix, _, method = raw.rpartition(".")
                            dest = attrs.get(prefix, cls if prefix == head else "") + "." + method
                        elif head not in local:
                            dest = aliases.get(head, mod + "." + head) + ("." + tail if tail else "")
                        calls.append((ident, dest, n.lineno, raw))
        for ident in ambiguous:
            del self.nodes[ident]
        for ident, dest, line, raw in calls:
            if ident not in self.nodes:
                continue
            if dest not in self.nodes and dest + ".__init__" in self.nodes:
                dest += ".__init__"
            if dest in self.nodes:
                self.out[ident].append([dest, line])
                self.into[dest].append([ident, line])
            else:
                self.unknown[ident].append([raw, line])

    def get_function_source(self, symbol):
        path, start, end = self.nodes[symbol]
        return dict(path=path, start=start, end=end,
                    code="\n".join(self.files[path].splitlines()[start-1:end]))

    def get_callers(self, symbol):
        return self.into.get(symbol, [])

    def get_callees(self, symbol):
        return self.out.get(symbol, [])

    def get_dependencies(self, path):
        return self.deps[path]


class Review:
    def __init__(self, files, path, texts):
        if files[path] != texts[0]:
            raise ValueError("Wrong base")
        self.path = path
        self.graphs = {k: Graph({**files, path: text})
                       for k, text in zip(("base", "A", "B"), texts, strict=True)}
        self._metrics = {k: v for k, v in compare(texts).items() if k != "versions"}

    def get_changed_blocks(self, version):
        a, b = [self.graphs[v].files[self.path].splitlines() for v in ("base", version)]
        return [dict(before=[i, j], after=[k, l], old=a[i:j], new=b[k:l])
                for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                if op != "equal"]

    def get_quality_metrics(self):
        return self._metrics

    def call(self, tool, version, **arguments):
        # Metrics are for the router only. No filesystem or execution tool is exposed.
        graph = self.graphs[version]
        if tool == "get_changed_blocks":
            if arguments:
                raise ValueError("Unexpected arguments")
            return self.get_changed_blocks(version)
        methods = {"get_callers": graph.get_callers, "get_callees": graph.get_callees,
                   "get_dependencies": graph.get_dependencies, "get_function_source": graph.get_function_source}
        method = methods[tool]
        if tool != "get_dependencies" and arguments["symbol"] not in graph.nodes:
            raise KeyError("Unknown symbol")
        return method(**arguments)

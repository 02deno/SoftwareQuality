"""Offline estimate for aligned base/A/B excerpts. Does not change the experiment."""
import json
import os
from code_context import excerpts
from statistics import mean, median

import tiktoken

from benchmark import CACHE, CACHE_ONLY, load_benchmark
from chat_policy import ChatPolicy, PROMPTS
from prompts import issue_for
from report import MANIFEST, replay


def audit():
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(CACHE))
    enc = tiktoken.get_encoding("o200k_base")
    count = lambda s: len(enc.encode_ordinary(s))
    rows = []
    tasks = load_benchmark()
    for pair in json.loads(MANIFEST.read_text(encoding="utf8"))["matches"]:
        if not pair["id"].startswith(("P", "S")):
            continue
        task = tasks[pair["task"]]
        sources = dict(zip(("base", "A", "B"), replay(pair, task), strict=True))
        variants = {k: excerpts(sources, k) for k in (5, 15, 30)}
        variants["ast15"] = excerpts(sources, 15, expand=True)
        variants["ast30"] = excerpts(sources, 30, expand=True)
        row = {"id": pair["id"]}
        for prompt in PROMPTS:
            system, user = ChatPolicy(None, prompt).messages(
                role="reviewer", path=pair["path"], issue=issue_for(pair, task),
                sources=sources, history=[])
            data = json.loads(user.content)
            for k, text in {"full": data["sources"], **variants}.items():
                data["sources"] = text
                size = count(system.content) + count(json.dumps(data, ensure_ascii=False))
                if isinstance(k, str) and k.startswith("ast"):
                    size = sum(count(m.content) for m in ChatPolicy(None, prompt).messages(
                        role="reviewer", path=pair["path"], issue=issue_for(pair, task),
                        sources=text, history=[], numbered=True))
                row[k] = max(row.get(k, 0), size)
        rows.append(row)
    for prefix in ("P", "S", ""):
        group = [r for r in rows if r["id"].startswith(prefix)]
        for k in ("full", 5, 15, 30, "ast15", "ast30"):
            values = [r[k] for r in group]
            print(prefix or "all", k, len(values), round(mean(values)), median(values),
                  max(values), max(group, key=lambda r: r[k])["id"],
                  "above 16k", sum(n > 16384 for n in values),
                  "above 32k", sum(n > 32768 for n in values))


if __name__ == "__main__":
    CACHE_ONLY.set(True)
    audit()

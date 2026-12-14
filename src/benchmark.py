"""Extract task and patch fields from pinned SWE-rebench tables."""
import gzip
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE_ONLY = ContextVar("cache_only", default=False)
CACHE = ROOT / "data" / ".cache"
RUNS = "ed7fa382d5a6bbdd1524a0fde184f76fc88982e8"
TASKS = "34d5a58864acf91613740a09ec5d205228dcfa39"
BASE = "https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard"
BUNDLE = CACHE / f"spring-{RUNS[:8]}-{TASKS[:8]}.json.gz"
PATCH_LIMIT = 500_000
COLUMNS = ["instance_id", "trajectory_id", "repo", "canonical_model", "company",
           "scaffold", "run_index", "resolved", "model_patch"]


def download(url, limit, attempts=3):
    if CACHE_ONLY.get():
        raise FileNotFoundError("Offline run requires cached benchmark, sources and archives")
    for attempt in range(attempts):
        try:
            with urlopen(Request(url, headers={"User-Agent": "blg625-patch-study"}),
                         timeout=90) as response:
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("Download limit exceeded")
                if response.headers.get("Content-Length") not in (None, str(len(data))):
                    raise OSError("Incomplete download")
                return data
        except OSError as error:
            if getattr(error, "code", None) in (403, 404, 410) or attempt == attempts - 1:
                raise
            time.sleep(2 ** attempt)


def table(suffix, revision, name, columns):
    import pyarrow.parquet as pq
    url = f"{BASE}{suffix}/resolve/{revision}/data/{name}.parquet"
    source = pq.ParquetFile(io.BytesIO(download(url, 250_000_000)))
    if not set(columns).issubset(source.schema_arrow.names):
        raise ValueError(f"Missing columns in {name}")
    return source.read(columns=columns).to_pylist()


def shard(i):
    rows = table("-trajectories", RUNS, f"python_spring2026/train-{i:05d}-of-00037", COLUMNS)
    # Retain only successful, non-OpenAI submissions. Keep counts for the audit.
    ids = {r["instance_id"] for r in rows}
    eligible = [r for r in rows if r["resolved"] == 1
                and "openai" not in (r["company"] or "").lower()
                and "gpt-" not in (r["canonical_model"] or "").lower()]
    for row in eligible:
        if len(row["model_patch"] or "") > PATCH_LIMIT:
            row["model_patch"] = None
            row["excluded"] = "oversize"
    return len(rows), ids, eligible


def load_benchmark():
    if BUNDLE.is_file():
        with gzip.open(BUNDLE, "rt", encoding="utf-8") as stream:
            return json.load(stream)

    catalog = {}
    for split in ("test", "2026_03"):
        for row in table("", TASKS, f"{split}-00000-of-00001",
                         ["instance_id", "repo", "base_commit", "problem_statement"]):
            key = row.pop("instance_id")
            if key in catalog and catalog[key]["base_commit"] != row["base_commit"]:
                raise ValueError(f"Conflicting revisions for {key}")
            catalog[key] = row
    tasks = {}
    total = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for number, (count, ids, submissions) in enumerate(pool.map(shard, range(37)), 1):
            total += count
            for key in sorted(ids):
                tasks.setdefault(key, {**catalog[key], "runs": []})
            for row in submissions:
                task = tasks[row.pop("instance_id")]
                if row.pop("repo") != task["repo"]:
                    raise ValueError("Repository mismatch")
                task["runs"].append(row)
            print(f"\rSWE-rebench {number}/37  ({total} kayıt)", end="", flush=True)
    print()
    if (total, len(tasks)) != (18468, 110):
        raise ValueError("Unexpected dataset size")
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = BUNDLE.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=3) as stream:
        json.dump(tasks, stream, ensure_ascii=False)
    tmp.replace(BUNDLE)
    return tasks


if __name__ == "__main__":
    data = load_benchmark()
    print(len(data), "görev,", sum(len(t["runs"]) for t in data.values()), "başarılı aday kaydı")

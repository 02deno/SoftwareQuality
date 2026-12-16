"""Prepare blinded main inputs and reusable static indexes before renting a GPU."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import warnings

from benchmark import CACHE, CACHE_ONLY, load_benchmark
from prompts import issue_for
from report import MANIFEST, replay
from repository import Graph, Review, snapshot


def pairs():
    rows = [p for p in json.loads(MANIFEST.read_bytes())["matches"] if p["id"].startswith("S")]
    if sorted(p["id"] for p in rows) != [f"S{i:02}" for i in range(1,51)]:
        raise ValueError("Expected S01-S50 exactly once")
    return rows


def location(pair):
    fingerprint = sha256(json.dumps(pair,sort_keys=True).encode())
    for file in ("main_inputs","analysis","repository","prompts","report","pairs"):
        fingerprint.update(Path(__file__).with_name(file+".py").read_bytes())
    return CACHE/"main-index"/(pair["id"]+"-"+fingerprint.hexdigest()[:16]+".json.gz")


def prepare(pair):
    file = location(pair)
    if file.exists():
        read(pair)
        return pair["id"]+" cached"
    task = load_benchmark()[pair["task"]]
    texts = replay(pair,task)
    issue = issue_for(pair,task)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        review = Review(snapshot(pair),pair["path"],texts)
    graphs = {v:{k:val for k,val in vars(g).items() if k!="files"} for v,g in review.graphs.items()}
    data = dict(issue=issue, path=pair["path"], metrics=review.get_quality_metrics(),graphs=graphs,
                files=review.graphs["base"].files, patches=texts[1:],
                digest=sha256(json.dumps([issue,*texts]).encode()).hexdigest())
    file.parent.mkdir(exist_ok=True,parents=True)
    tmp = file.with_suffix(".part")
    with gzip.open(tmp,"wt",encoding="utf8",compresslevel=1) as stream:
        json.dump(data,stream,ensure_ascii=False,allow_nan=False)
    tmp.replace(file)
    read(pair)
    return pair["id"]+" ready"


def read(pair):
    with gzip.open(location(pair),"rt",encoding="utf8") as stream:
        data = json.load(stream)
    review = Review.__new__(Review)
    review.path,review._metrics,review.graphs = data["path"],data["metrics"],{}
    texts = [data["files"][review.path],*data["patches"]]
    if sha256(json.dumps([data["issue"],*texts]).encode()).hexdigest()!=data["digest"]:
        raise ValueError("Blinded input checksum mismatch")
    for v,source in zip(("base","A","B"),texts,strict=True):
        graph = Graph.__new__(Graph)
        vars(graph).update(data["graphs"][v])
        graph.files = {**data["files"], review.path:source}
        review.graphs[v] = graph
    return review,data["issue"],data["digest"]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers",type=int,default=2)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        jobs = [pool.submit(prepare,p) for p in pairs()]
        for job in jobs:
            print(job.result(),flush=True)

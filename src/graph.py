"""Generate the offline Scrapy explorer without ratings or model metadata."""
import json
from pathlib import Path

from report import MANIFEST, ROOT, load_benchmark, replay
from repository import Review, snapshot


def export(review):
    base = review.graphs["base"]
    versions = {}
    for version, g in review.graphs.items():
        versions[version] = dict(nodes=g.nodes, out=g.out, unknown=g.unknown,
                                 imports=g.deps[review.path], source=g.files[review.path],
                                 blocks=review.get_changed_blocks(version))
    return dict(path=review.path, files={k: v for k, v in base.files.items() if k != review.path},
                versions=versions)


def main():
    pair = json.loads(MANIFEST.read_text(encoding="utf8"))["matches"][0]
    if pair["path"] != "scrapy/pqueues.py":
        raise ValueError("Expected Scrapy P01")
    review = Review(snapshot(pair), pair["path"], replay(pair, load_benchmark()[pair["task"]]))
    data = json.dumps(export(review), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    target = ROOT / "results/graph.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(template.replace("__DATA__", data), encoding="utf8")
    for version, graph in review.graphs.items():
        print(version, len(graph.nodes), "symbols,", sum(map(len, graph.out.values())), "calls")


if __name__ == "__main__":
    main()

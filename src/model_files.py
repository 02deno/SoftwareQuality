"""Download only pinned tokenizer files, never model weights or executable code."""
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PROFILES = json.loads((ROOT/"configs/models.json").read_text(encoding="utf8"))


def served_name(key):
    return key+"-"+PROFILES[key]["revision"][:12]


def folder(profile):
    return ROOT/"data/.cache/tokenizers"/profile["revision"]


def fetch(profile):
    path = folder(profile)
    path.mkdir(exist_ok=True, parents=True)
    for file in ("config.json", "tokenizer_config.json", "tokenizer.json"):
        out = path/file
        if out.exists():
            continue
        url = f"https://huggingface.co/{profile['repo']}/resolve/{profile['revision']}/{file}"
        with urlopen(url, timeout=90) as response:
            raw = response.read(50_000_001)
        if len(raw)>50_000_000:
            raise ValueError("Unexpected tokenizer size")
        json.loads(raw)
        out.write_bytes(raw)
    if not json.loads((path/"tokenizer_config.json").read_bytes()).get("chat_template"):
        out = path/"chat_template.jinja"
        if not out.exists():
            url = f"https://huggingface.co/{profile['repo']}/resolve/{profile['revision']}/chat_template.jinja"
            with urlopen(url, timeout=60) as response:
                template = response.read(500001)
            if len(template)>500000:
                raise ValueError("Unexpected template size")
            out.write_bytes(template)


if __name__ == "__main__":
    for key, profile in PROFILES.items():
        print(key, flush=True)
        fetch(profile)

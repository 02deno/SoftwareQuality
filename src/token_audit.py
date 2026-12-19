"""Local first-turn counts with pinned tokenizers and sandboxed chat templates."""
import json
from datetime import date
from statistics import mean
from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer

from benchmark import CACHE_ONLY, load_benchmark
from chat_policy import ChatPolicy, PROMPTS, tool_schema
from code_context import excerpts
from model_files import folder, PROFILES, ROOT
from model_pilot import LocalChat
from prompts import issue_for
from report import MANIFEST, replay
from workflow import TOOLS

SCHEMAS = [tool_schema(k,v) for k,v in TOOLS.items()]


def fail(message):
    raise ValueError(message)


def counter(profile, *, show_template=False):
    path = folder(profile)
    config = json.loads((path/"tokenizer_config.json").read_bytes())
    template = config.get("chat_template") or (path/"chat_template.jinja").read_text(encoding="utf8")
    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                        extensions=["jinja2.ext.loopcontrols"])
    env.filters["tojson"] = lambda x, **kw: json.dumps(x,ensure_ascii=False,**kw)
    env.globals.update(raise_exception=fail, strftime_now=date(2026,12,14).strftime)
    render = env.from_string(template).render
    enc = Tokenizer.from_file(str(path/"tokenizer.json"))
    enc.no_truncation()
    enc.no_padding()

    def count(messages, tools):
        text = render(messages=messages, tools=tools, bos_token=config["bos_token"],
                      eos_token=config["eos_token"], add_generation_prompt=True)
        if messages[-1]["content"] not in text:
            raise ValueError("Missing input in chat template")
        return text if show_template else len(enc.encode(text,add_special_tokens=False).ids)
    return count


def audit():
    tasks = load_benchmark()
    counters = {k:counter(p) for k,p in PROFILES.items()}
    rows = []
    for pair in json.loads(MANIFEST.read_text(encoding="utf8"))["matches"]:
        if not pair["id"].startswith(("P","S")):
            continue
        task = tasks[pair["task"]]
        sources = dict(zip(("base","A","B"),replay(pair,task),strict=True))
        for radius in (15,30):
            context = excerpts(sources,radius,expand=True)
            for prompt in PROMPTS:
                for role in ("reviewer","investigator"):
                    system,user = ChatPolicy(None,prompt).messages(role=role,issue=issue_for(pair,task),
                        path=pair["path"],sources=context,history=[],numbered=True)
                    client = LocalChat("audit",0,625,False)
                    if role=="investigator":
                        client = client.bind_tools(SCHEMAS)
                    body,_ = client.request_body([system,user])
                    for key,count in counters.items():
                        n = count(body["messages"], body.get("tools"))
                        rows.append(dict(model=key,id=pair["id"],radius=radius,prompt=prompt,role=role,tokens=n))
    for model in counters:
        for r in (15,30):
            subset = [x for x in rows if x["model"]==model and x["radius"]==r]
            if len(subset)!=220:
                raise ValueError("Incomplete sample")
            for role in ("reviewer","investigator"):
                group = [x for x in subset if x["role"]==role]
                peak = max(group,key=lambda x:x["tokens"])
                print(model,r,role,round(mean(x["tokens"] for x in group)),peak["tokens"],peak["id"])
    target = ROOT/"results/raw/token-audit-visible-v1.json"
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(dict(profiles=PROFILES,rows=rows),indent=2),encoding="utf8")


if __name__=="__main__":
    CACHE_ONLY.set(True)
    audit()

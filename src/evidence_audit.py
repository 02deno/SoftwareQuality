"""Offline only. Inspect GPT-OSS tool rendering without altering the pilot protocol."""
import json
import csv

from benchmark import CACHE_ONLY, load_benchmark
from citation_trial import CitationChat
from chat_policy import ChatPolicy, PROMPTS
from code_context import excerpts
from model_files import PROFILES, ROOT
from repository import Review
from model_pilot import LocalChat
from prompts import issue_for
from report import MANIFEST, replay
from token_audit import SCHEMAS, counter


def audit():
    token = CACHE_ONLY.set(True)
    try:
        return measure()
    finally:
        CACHE_ONLY.reset(token)


def measure():
    tasks = load_benchmark()
    render = counter(PROFILES["gpt-oss"],show_template=True)
    count = counter(PROFILES["gpt-oss"])
    client = LocalChat("audit",0,625,False).bind_tools(SCHEMAS)
    trial_client = CitationChat("audit",0,625,False,max_tokens=4096)
    candidate = trial_client.bind_tools(SCHEMAS)
    results = []
    for pair in json.loads(MANIFEST.read_bytes())["matches"]:
        if not pair["id"].startswith(("P","S")):
            continue
        task = tasks[pair["task"]]
        sources = dict(zip(("base","A","B"),replay(pair,task),strict=True))
        context = excerpts(sources,15,expand=True)
        review = Review({pair["path"]:sources["base"]},pair["path"],list(sources.values()))
        history = [dict(tool="get_changed_blocks",version=v,args={},
                        result=review.get_changed_blocks(v)) for v in ("A","B")]
        for prompt in PROMPTS:
            def build(role,events):
                return ChatPolicy(None,prompt).messages(role=role,issue=issue_for(pair,task),
                    path=pair["path"],sources=context,history=events,numbered=True)
            messages = build("investigator",[])
            body,_ = client.request_body(messages)
            msg,tools = body["messages"],body["tools"]
            old = count(msg,tools)
            original = render(msg,tools).split("type submit_decision = ",1)[1].split("}) =>",1)[0]
            body,(_,refs) = candidate.request_body(messages)
            msg,tools = body["messages"],body["tools"]
            trial = render(msg,tools).split("type submit_decision = ",1)[1].split("}) =>",1)[0]
            reviewer,_ = trial_client.request_body(build("reviewer",[]))
            after,_ = candidate.request_body(build("investigator",history))
            results.append(dict(task=pair["id"],prompt=prompt,original_any="evidence: any[]" in original,
                ids_rendered=bool(refs) and all(json.dumps(k) in trial for k in refs),
                original=old,reviewer=count(reviewer["messages"],None),
                investigator=count(msg,tools),after_blocks=count(after["messages"],after["tools"])))
    return results


if __name__=="__main__":
    rows = audit()
    print("cases",len(rows),"any[]",sum(r["original_any"] for r in rows),
          "all IDs rendered",sum(r["ids_rendered"] for r in rows))
    for i in ("original","reviewer","investigator","after_blocks"):
        peak = max(rows,key=lambda r:r[i])
        print(i,peak["task"],peak[i],"over limit 2048 / 4096",
              [sum(r[i]+n>32768 for r in rows) for n in (2048,4096)])
    with (ROOT/"docs/citation_context.csv").open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

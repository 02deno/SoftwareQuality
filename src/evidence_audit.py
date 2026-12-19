"""Offline only. Inspect GPT-OSS tool rendering without altering the pilot protocol."""
import json

from benchmark import CACHE_ONLY, load_benchmark
from chat_policy import ChatPolicy, PROMPTS
from code_context import excerpts
from model_files import PROFILES
from model_pilot import LocalChat
from prompts import issue_for
from report import MANIFEST, replay
from token_audit import SCHEMAS, counter


def choices(lines, path):
    """One visible citation in the main file, first turn only."""
    return {f"{v}:{n}":dict(version=v,path=p,line=n)
            for (v,p,n),code in lines.items() if p==path and code.strip()}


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
    results = []
    for pair in json.loads(MANIFEST.read_bytes())["matches"]:
        if not pair["id"].startswith(("P","S")):
            continue
        task = tasks[pair["task"]]
        sources = dict(zip(("base","A","B"),replay(pair,task),strict=True))
        context = excerpts(sources,15,expand=True)
        for prompt in PROMPTS:
            messages = ChatPolicy(None,prompt).messages(role="investigator",issue=issue_for(pair,task),
                path=pair["path"],sources=context,history=[],numbered=True)
            body,lines = client.request_body(messages)
            msg,tools = body["messages"],body["tools"]
            old = count(msg,tools)
            original = render(msg,tools).split("type submit_decision = ",1)[1].split("}) =>",1)[0]
            refs = choices(lines,pair["path"])
            fields = tools[-1]["function"]["parameters"]
            del fields["properties"]["evidence"]
            fields["required"].remove("evidence")
            fields["required"].append("citation")
            fields["properties"]["citation"] = dict(type="string",enum=list(refs))
            system = msg[0]["content"]
            start = system.index("evidence [{version,path,line}]")
            end = system.index("The host will extract",start)
            msg[0]["content"] = (system[:start] + "citation. Keep the reason under 100 words. "
                "Select one visible citation ID (version:line). " + system[end:])
            trial = render(msg,tools).split("type submit_decision = ",1)[1].split("}) =>",1)[0]
            results.append((pair["id"],"evidence: any[]" in original,
                            bool(refs) and all(json.dumps(k) in trial for k in refs),
                            old,count(msg,tools)))
    return results


if __name__=="__main__":
    rows = audit()
    print("cases",len(rows),"any[]",sum(r[1] for r in rows),"all IDs rendered",sum(r[2] for r in rows))
    for i in (3,4):
        peak = max(rows,key=lambda r:r[i])
        print("original" if i==3 else "trial",peak[0],peak[i],"over limit",sum(r[i]+2048>32768 for r in rows))

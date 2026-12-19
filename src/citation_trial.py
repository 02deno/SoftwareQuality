"""Isolated GPT-OSS P01 diagnostic. Never contributes to the frozen pilot."""
import argparse
import json
from dataclasses import dataclass

from langchain_core.messages import AIMessage

from benchmark import ROOT
from chat_policy import ChatPolicy, PROMPTS
from experiment import run, citation_group
from model_files import PROFILES, served_name
from model_pilot import LocalChat, attach_quotes, check_server


def citation_map(lines, path):
    files = {}
    refs = {}
    for (version,file,n),code in lines.items():
        if not code.strip():
            continue
        tag = "" if file == path else files.setdefault(file,f"F{len(files)+1}")
        key = f"{version}:{tag}:{n}" if tag else f"{version}:{n}"
        refs[key] = dict(version=version,path=file,line=n)
    if not refs:
        raise ValueError("No visible nonblank citation")
    return refs,{tag:file for file,tag in files.items()}


@dataclass(frozen=True)
class CitationChat(LocalChat):
    max_tokens: int = 2048

    def settings(self):
        return {**super().settings(),"max_tokens":self.max_tokens}

    def request_body(self,messages):
        body,lines = super().request_body(messages)
        path = json.loads(messages[-1].content)["path"]
        refs,files = citation_map(lines,path)
        fields = (body["tools"][-1]["function"]["parameters"] if self.tools else
                  body["response_format"]["json_schema"]["schema"])
        del fields["properties"]["evidence"]
        fields["required"].remove("evidence")
        fields["required"].append("citation")
        fields["properties"]["citation"] = dict(type="string",enum=list(refs))
        system = body["messages"][0]["content"]
        start = system.index("evidence [{version,path,line}]")
        end = system.index("The host will extract",start)
        instruction = ("citation. Keep the reason under 100 words. "
                       "Select one visible citation ID (version:line). ")
        if files:
            instruction += ("For other files use version:fileID:line. File IDs: "
                            + json.dumps(files) + ". ")
        body["messages"][0]["content"] = system[:start]+instruction+system[end:]
        return body,(lines,refs)

    def decode_decision(self,content,context):
        lines,refs = context
        decision = json.loads(content)
        if not isinstance(decision,dict) or "evidence" in decision:
            raise ValueError("Expected one citation ID")
        key = decision.pop("citation",None)
        if not isinstance(key,str) or key not in refs:
            raise ValueError("Invalid citation ID")
        decision["evidence"] = [dict(refs[key])]
        return attach_quotes(json.dumps(decision),lines)

    def invoke(self,messages):
        if self.live:
            return super().invoke(messages)
        _,context = self.request_body(messages)
        data = json.loads(messages[-1].content)
        if self.tools and not data["observations"]:
            return super().invoke(messages)
        raw = dict(choice="Denk",clarity=0,change=0,reason="Simulation only",
                   citation=next(iter(context[1])))
        return AIMessage(content=self.decode_decision(json.dumps(raw),context))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--prompt",choices=PROMPTS)
    parser.add_argument("--max-tokens",type=int,choices=(2048,4096),default=2048)
    args = parser.parse_args()
    model = served_name("gpt-oss")
    if args.live:
        check_server(model,args.port)
    failures = []
    for prompt in PROMPTS:
        if args.prompt and args.prompt != prompt:
            continue
        if args.live:
            for path in (ROOT/"results/raw"/citation_group(args.max_tokens)).glob("*/runs.jsonl"):
                for line in path.read_text(encoding="utf8").splitlines():
                    row = json.loads(line)
                    if not row["simulated"] and row["prompt"] == prompt:
                        raise SystemExit(f"Already attempted {prompt}. Check {path}")
        client = CitationChat(model,args.port,625,args.live,temperature=0.2,max_tokens=args.max_tokens)
        try:
            run("P01",True,policy_factory=lambda:ChatPolicy(lambda:client,prompt),
                radius=15,model=model,prompt=prompt,simulated=not args.live,
                revision=PROFILES["gpt-oss"]["revision"],generation=client.settings(),
                citation_trial=True)
        except SystemExit as error:
            failures.append((prompt,str(error)))
    if failures:
        raise SystemExit(str(failures))


if __name__=="__main__":
    main()

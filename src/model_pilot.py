"""Paired multi-model pilots. No network unless --live is explicitly given."""
import argparse
import json
import os
from dataclasses import dataclass, replace
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from langchain_core.messages import AIMessage

from chat_policy import ChatPolicy, PROMPTS
from experiment import run
from model_files import PROFILES, served_name
from workflow import Decision


def pointer_schema(lines):
    schema = Decision.model_json_schema()
    evidence = schema.pop("$defs")["Evidence"]
    evidence["properties"].pop("quote")
    evidence["required"].remove("quote")
    groups = {}
    for (version,path,n),line in lines.items():
        if line.strip():
            groups.setdefault((version,path),[]).append(n)
    options = []
    for (version,path),numbers in groups.items():
        options.append(dict(type="object",additionalProperties=False,required=evidence["required"],
            properties=dict(version=dict(type="string",enum=[version]),path=dict(type="string",enum=[path]),
                            line=dict(type="integer",enum=sorted(numbers)))))
    schema["properties"]["evidence"].update(items=dict(anyOf=options),maxItems=2)
    return schema


def visible_lines(data):
    """Resolve only exact locations shown in this role's transcript."""
    lines = {}
    for v,text in data["sources"].items():
        for raw in text.split("\n"):
            number,_,code = raw.partition(" ")
            if number.isdecimal():
                lines[v,data["path"],int(number)] = code
    for event in data["observations"]:
        out = event["result"]
        if event["tool"]=="get_function_source":
            for n,code in enumerate(out["code"].splitlines(),out["start"]):
                lines[event["version"],out["path"],n] = code
        elif event["tool"]=="get_changed_blocks":
            for block in out:
                for side,field,v in (("before","old","base"),("after","new",event["version"])):
                    for n,code in enumerate(block[field],block[side][0]+1):
                        lines[v,data["path"],n] = code
    return lines


def attach_quotes(content, lines):
    decision = json.loads(content)
    for ref in decision["evidence"]:
        quote = lines.get((ref["version"],ref["path"],ref["line"]))
        if not quote or not quote.strip():
            raise ValueError("Evidence outside supplied source or blank")
        if "quote" in ref and ref["quote"] != quote:
            raise ValueError("Evidence quote mismatch")
        ref["quote"] = quote
    return json.dumps(decision)


@dataclass(frozen=True)
class LocalChat:
    name: str
    port: int
    seed: int
    live: bool
    tools: tuple = ()
    temperature: float = 0

    def bind_tools(self, tools):
        return replace(self, tools=tuple(tools))

    def settings(self):
        return dict(seed=self.seed, temperature=self.temperature, max_tokens=2048)

    def invoke(self, messages):
        if not self.live:
            # Exercise escalation, tool access and M6 without inferring anything.
            data = json.loads(messages[-1].content)
            if self.tools and not data["observations"]:
                return AIMessage(content="", tool_calls=[dict(name="get_changed_blocks",
                                 args={"version":"A"}, id="simulation")])
            for version, text in data["sources"].items():
                for row in text.splitlines():
                    n, _, quote = row.partition(" ")
                    if quote.strip():
                        evidence = dict(version=version, line=int(n), path=data["path"], quote=quote)
                        return AIMessage(content=json.dumps(dict(choice="Denk", clarity=0,
                            change=0, reason="Synthetic test only", evidence=[evidence])))
            raise ValueError("No visible lines")
        body,lines = self.request_body(messages)
        return self.send(body,lines)

    def request_body(self, messages):
        """Build exactly the same payload for local token audits and live requests."""
        body = dict(model=self.name, **self.settings(),
                    messages=[dict(role="system" if m.type=="system" else "user",
                                   content=m.content) for m in messages])
        lines = visible_lines(json.loads(messages[-1].content))
        schema = pointer_schema(lines)
        system = body["messages"][0]
        system["content"] = system["content"].replace(json.dumps(Decision.model_json_schema()),
            "the supplied schema. Fields: choice, clarity, change, reason, evidence [{version,path,line}].")
        system["content"] += (
            " Keep the reason under 100 words. Cite one or two relevant visible nonblank "
            "line numbers with exact path and version. The host will extract the source text. "
            "If tools are offered, use them only if needed. Never repeat a request. "
            "Symbols must be full package.module.Class.method or package.module.function "
            "without src/ or .py. Use submit_decision if offered to finish.")
        if self.tools:
            finish = dict(type="function",function=dict(name="submit_decision",
                description="Finish the review with a validated decision.",parameters=schema))
            body.update(tools=[*self.tools,finish], tool_choice="required", parallel_tool_calls=False)
        else:
            body["response_format"] = dict(type="json_schema",
                json_schema=dict(name="decision",strict=True,schema=schema))
        return body,lines

    def decode_decision(self, content, lines):
        return attach_quotes(content,lines)

    def send(self, body, lines):
        headers = {"Content-Type":"application/json"}
        if os.getenv("VLLM_API_KEY"):
            headers["Authorization"] = "Bearer "+os.environ["VLLM_API_KEY"]
        req = Request(f"http://127.0.0.1:{self.port}/v1/chat/completions",
                      data=json.dumps(body).encode(), headers=headers)
        try:
            with urlopen(req, timeout=300) as response:
                result = json.load(response)
        except HTTPError as exc:
            detail = exc.read(8192).lower()
            if exc.code in (400,413) and any(k in detail for k in (b"context",b"too long",b"maximum length")):
                raise ValueError("Context length exceeded") from exc
            raise
        if result["model"] != self.name:
            raise ValueError("Unexpected served model")
        if result["choices"][0].get("finish_reason") == "length":
            raise ValueError("Output token limit exceeded")
        message = result["choices"][0]["message"]
        calls = [dict(id=c["id"], name=c["function"]["name"],
                      args=json.loads(c["function"]["arguments"]))
                 for c in message.get("tool_calls") or []]
        usage = result.get("usage")
        counts = None if not usage else dict(input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"], total_tokens=usage["total_tokens"])
        content = message.get("content") or ""
        if len(calls)==1 and calls[0]["name"]=="submit_decision" and self.tools:
            content,calls = json.dumps(calls[0]["args"]),[]
        if not calls:
            content = self.decode_decision(content,lines)
        return AIMessage(content=content, tool_calls=calls,
                         usage_metadata=counts)


def check_server(name, port):
    headers = {}
    if os.getenv("VLLM_API_KEY"):
        headers["Authorization"] = "Bearer "+os.environ["VLLM_API_KEY"]
    req = Request(f"http://127.0.0.1:{int(port)}/v1/models", headers=headers)
    with urlopen(req,timeout=15) as response:
        served = json.load(response)["data"]
    if not any(m["id"]==name for m in served):
        raise SystemExit(f"Missing {name} on port {port}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", nargs=3, action="append", metavar=("NAME","REVISION","PORT"))
    parser.add_argument("--profile", choices=PROFILES, action="append")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--pilot", choices=[f"P{i:02}" for i in range(1,6)])
    parser.add_argument("--radius", type=int, nargs="+", default=[15], choices=[15,30])
    parser.add_argument("--repeats", type=int, default=1, choices=[1,2,3])
    args = parser.parse_args()
    if args.live and not (args.model or args.profile):
        parser.error("Select a pinned --profile or provide --model NAME REVISION PORT")
    models = list(args.model or [])
    for i,key in enumerate(args.profile or []):
        models.append((served_name(key), PROFILES[key]["revision"], args.port+i))
    if not models:
        models = [(key,"mock",8000+i) for i,key in enumerate(PROFILES)]
    if args.live:
        for name, _, port in models:
            check_server(name,port)
    failed = []
    for name, revision, port in models:
        for radius in args.radius:
            for prompt in PROMPTS:
                for repeat in range(1, args.repeats+1):
                    client = LocalChat(name, int(port), 624+repeat, args.live,temperature=args.temperature)
                    try:
                        run(args.pilot, True, policy_factory=lambda: ChatPolicy(lambda:client,prompt),
                            radius=radius, model=name, revision=revision, prompt=prompt,
                            simulated=not args.live, repeat=repeat, generation=client.settings())
                    except SystemExit as error:
                        failed.append((name, radius, prompt, repeat, str(error)))
    if failed:
        raise SystemExit(str(failed))


if __name__ == "__main__":
    main()

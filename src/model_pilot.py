"""Paired multi-model pilots. No network unless --live is explicitly given."""
import argparse
import json
import os
from dataclasses import dataclass, replace
from urllib.request import Request, urlopen

from langchain_core.messages import AIMessage

from chat_policy import ChatPolicy, PROMPTS
from experiment import run
from model_files import PROFILES, served_name


@dataclass(frozen=True)
class LocalChat:
    name: str
    port: int
    seed: int
    live: bool
    tools: tuple = ()

    def bind_tools(self, tools):
        return replace(self, tools=tuple(tools))

    def settings(self):
        return dict(seed=self.seed, temperature=0, max_tokens=2048)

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
        body = dict(model=self.name, **self.settings(),
                    messages=[dict(role="system" if m.type=="system" else "user",
                                   content=m.content) for m in messages])
        if self.tools:
            body.update(tools=self.tools, tool_choice="auto", parallel_tool_calls=False)
        headers = {"Content-Type":"application/json"}
        if os.getenv("VLLM_API_KEY"):
            headers["Authorization"] = "Bearer "+os.environ["VLLM_API_KEY"]
        req = Request(f"http://127.0.0.1:{self.port}/v1/chat/completions",
                      data=json.dumps(body).encode(), headers=headers)
        with urlopen(req, timeout=300) as response:
            result = json.load(response)
        if result["model"] != self.name:
            raise ValueError("Unexpected served model")
        message = result["choices"][0]["message"]
        calls = [dict(id=c["id"], name=c["function"]["name"],
                      args=json.loads(c["function"]["arguments"]))
                 for c in message.get("tool_calls") or []]
        usage = result.get("usage")
        counts = None if not usage else dict(input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"], total_tokens=usage["total_tokens"])
        return AIMessage(content=message.get("content") or "", tool_calls=calls,
                         usage_metadata=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", nargs=3, action="append", metavar=("NAME","REVISION","PORT"))
    parser.add_argument("--profile", choices=PROFILES, action="append")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--live", action="store_true")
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
            headers = {}
            if os.getenv("VLLM_API_KEY"):
                headers["Authorization"] = "Bearer "+os.environ["VLLM_API_KEY"]
            req = Request(f"http://127.0.0.1:{int(port)}/v1/models", headers=headers)
            with urlopen(req,timeout=15) as response:
                served = json.load(response)["data"]
            if not any(m["id"]==name for m in served):
                parser.error(f"Missing {name} on port {port}")
    failed = []
    for name, revision, port in models:
        for radius in args.radius:
            for prompt in PROMPTS:
                for repeat in range(1, args.repeats+1):
                    client = LocalChat(name, int(port), 624+repeat, args.live)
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

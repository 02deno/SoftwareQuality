"""LangGraph review routing and bounded, isolated role executions."""
import json
from copy import deepcopy
from time import perf_counter
from typing import Literal, TypedDict

from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field
from code_context import excerpts, ranges

TOOLS = {"get_callers": "symbol", "get_callees": "symbol",
         "get_function_source": "symbol", "get_changed_blocks": None,
         "get_dependencies": "path"}
BUDGET = 4
CHOICES = ("A", "B", "Denk")


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)


class Evidence(StrictModel):
    version: Literal["base", "A", "B"]
    path: str
    line: int = Field(gt=0)
    quote: str


class Decision(StrictModel):
    choice: Literal["A", "B", "Denk"]
    clarity: int = Field(ge=-2, le=2)
    change: int = Field(ge=-2, le=2)
    reason: str = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)


class ToolRequest(StrictModel):
    tool: str
    version: Literal["base", "A", "B"]
    args: dict[str, str]


def route(metric, reviewer):
    if metric not in CHOICES or reviewer not in CHOICES:
        return "invalid"
    if "Denk" in (metric, reviewer):
        return "tie"
    return "agree" if metric == reviewer else "disagree"


def verify(decision, review, visible):
    parsed = Decision.model_validate(decision)
    if not parsed.reason.strip():
        raise ValueError("Missing reason")
    for ref in parsed.evidence:
        ranges = visible.get((ref.version, ref.path), ())
        if not any(lo <= ref.line <= hi for lo, hi in ranges):
            raise ValueError("Evidence outside supplied source")
        actual = review.graphs[ref.version].files[ref.path].splitlines()[ref.line-1].strip()
        if not actual or actual != ref.quote.strip():
            raise ValueError("Evidence quote mismatch")
    return parsed.model_dump()


class RoleState(TypedDict, total=False):
    trace: list[dict]
    step: dict
    decision: dict


def run_role(review, issue, role, policy, *, allow_tools=True, context=None):
    """Run an isolated graph. No routing state or other role transcript enters the policy."""
    budget = BUDGET if role == "investigator" and allow_tools else 0
    sources = {v: g.files[review.path] for v, g in review.graphs.items()}
    visible = {(v, review.path): [(1, len(s.splitlines()))] for v, s in sources.items()}
    if context is not None:
        sources = context
        visible = {(v, review.path): ranges(text) for v, text in sources.items()}
    result = dict(role=role, budget=budget, trace=[], decision=None, error=None, steps=0)
    invoke = RunnableLambda(lambda context: policy(**context), name=role)

    def agent(state):
        result["steps"] += 1
        step = invoke.invoke(dict(role=role, issue=issue, path=review.path, sources=sources.copy(),
                                  tools=TOOLS.copy() if len(state["trace"]) < budget else {},
                                  history=deepcopy(state["trace"]),
                                  **({"numbered": True} if context is not None else {})))
        if not isinstance(step, dict):
            raise ValueError("Expected structured step")
        return {"step": step}

    def execute(state):
        if len(state["trace"]) >= budget:
            raise ValueError("Tool budget exceeded")
        request = ToolRequest.model_validate(state["step"])
        name, version, args = request.tool, request.version, request.args
        if name not in TOOLS:
            raise ValueError("Unavailable tool")
        arg = TOOLS[name]
        if set(args) != ({arg} if arg else set()):
            raise ValueError("Invalid tool arguments")
        before = perf_counter()
        output = review.call(name, version, **args)
        event = dict(tool=name, version=version, args=args, result=output,
                     ms=round((perf_counter()-before)*1000, 3))
        if name == "get_function_source":
            visible.setdefault((version, output["path"]), []).append((output["start"], output["end"]))
        if name == "get_changed_blocks":
            for block in output:
                for side, key in (("base", "before"), (version, "after")):
                    start, end = block[key]
                    visible[side, review.path].append((start+1, end))
        if name == "get_callees":
            event["unresolved"] = review.graphs[version].unknown.get(args["symbol"], [])
        result["trace"] = [*state["trace"], event]
        return {"trace": result["trace"]}

    def validate(state):
        if "tool" in state["step"]:
            raise ValueError("Tool budget exceeded")
        return {"decision": verify(state["step"], review, visible)}

    graph = StateGraph(RoleState)
    graph.add_node("agent", agent)
    graph.add_node("validate", validate)
    graph.add_edge(START, "agent")
    if budget:
        graph.add_node("tools", execute)
        graph.add_conditional_edges("agent", lambda s: "tools" if "tool" in s["step"] else "validate",
                                    ["tools", "validate"])
        graph.add_edge("tools", "agent")
    else:
        graph.add_edge("agent", "validate")
    graph.add_edge("validate", END)
    started = perf_counter()
    try:
        run = graph.compile().invoke({"trace":[]}, config={"recursion_limit":2*BUDGET+4})
        result["decision"] = run["decision"]
    except (KeyError, TypeError, ValueError, OSError, AttributeError, IndexError) as exc:
        result["error"] = type(exc).__name__ + ": " + str(exc)[:180]
    result["ms"] = round((perf_counter()-started)*1000, 3)
    if hasattr(policy, "usage"):
        result["usage"] = policy.usage
    return result


class ReviewState(TypedDict, total=False):
    experiment: bool
    metrics: dict
    reviewer: dict
    investigator: dict | None
    no_tools: dict | None
    route: str
    escalated: bool
    methods: dict
    final_role: str
    final: dict | None
    error: str | None


def vote(role):
    return role["decision"]["choice"] if role and role["decision"] else None


def routing(state):
    reason = route(state["metrics"]["preference"], vote(state["reviewer"]))
    return {"route":reason, "escalated":reason in ("tie","disagree")}


def finalize(state):
    first, second = state["reviewer"], state.get("investigator")
    selected = second if state["escalated"] else first
    methods = {"M1":state["metrics"]["preference"], "M2":vote(first), "M4":vote(selected)}
    if state["experiment"]:
        methods["M3"] = vote(second)
        methods["M6"] = vote(state["no_tools"] if state["escalated"] else first)
    return dict(methods=methods, final_role=selected["role"],
                final=selected["decision"], error=selected["error"])


def build_graph(review, issue, policy, *, radius=None, context=None):
    graph = StateGraph(ReviewState)
    if radius is not None:
        if context is not None:
            raise ValueError("Supply radius or prepared context")
        context = excerpts({v:g.files[review.path] for v,g in review.graphs.items()},
                           radius, expand=True)

    def role_node(key, role, allow_tools):
        def run(state):
            return {key:run_role(review, issue, role, deepcopy(policy), allow_tools=allow_tools,
                                 context=context)}
        return run

    graph.add_node("metrics_node", lambda state: {"metrics":review.get_quality_metrics()})
    graph.add_node("first_review", role_node("reviewer", "reviewer", False))
    graph.add_node("router", routing)
    graph.add_node("investigate", role_node("investigator", "investigator", True))
    graph.add_node("control", role_node("no_tools", "investigator", False))
    graph.add_node("finalize", finalize)
    graph.add_edge(START, "metrics_node")
    graph.add_edge(START, "first_review")
    graph.add_edge(["metrics_node", "first_review"], "router")
    graph.add_conditional_edges("router",
        lambda s: "investigate" if s["experiment"] or s["escalated"] else "finalize",
        ["investigate", "finalize"])
    graph.add_conditional_edges("investigate",
        lambda s: "control" if s["experiment"] and s["escalated"] else "finalize",
        ["control", "finalize"])
    graph.add_edge("control", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()


def evaluate(review, issue, policy, experiment=False, *, radius=None, context=None):
    return build_graph(review, issue, policy, radius=radius, context=context).invoke(
        dict(experiment=experiment, investigator=None, no_tools=None))


def append_record(stream, record):
    stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False)+"\n")
    stream.flush()

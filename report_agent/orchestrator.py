from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from . import db, facts
from .agents import analyst, factchecker, planner, writer
from .tracing import flush, observe


class State(TypedDict, total=False):
    topic: str
    max_attempts: int
    ddl: str
    plan: list
    facts: list
    facts_text: str
    fact_numbers: set
    report: str
    verdict: dict
    feedback: Optional[str]
    attempts: int
    trace: list


@observe(name="plan")
def plan_node(state):
    ddl = db.schema_ddl()
    return {"ddl": ddl, "plan": planner.plan(state["topic"], ddl)}


@observe(name="analyze")
def analyze_node(state):
    collected = analyst.gather(state["plan"])
    return {
        "facts": collected,
        "facts_text": facts.render(collected),
        "fact_numbers": facts.numbers(collected),
    }


@observe(name="write")
def write_node(state):
    report = writer.write(state["topic"], state["facts_text"], state.get("feedback"))
    attempt = state.get("attempts", 0) + 1
    return {"report": report, "attempts": attempt, "trace": state.get("trace", []) + [{"attempt": attempt}]}


@observe(name="factcheck")
def factcheck_node(state):
    verdict = factchecker.check(state["report"], state["fact_numbers"])
    state["trace"][-1]["verdict"] = verdict
    feedback = None if verdict["ok"] else ", ".join(str(n) for n in verdict["ungrounded"])
    return {"verdict": verdict, "feedback": feedback, "trace": state["trace"]}


def after_factcheck(state):
    if state["verdict"]["ok"]:
        return END
    return "write" if state["attempts"] < state["max_attempts"] else END


def _build():
    g = StateGraph(State)
    g.add_node("plan", plan_node)
    g.add_node("analyze", analyze_node)
    g.add_node("write", write_node)
    g.add_node("factcheck", factcheck_node)
    g.add_edge(START, "plan")
    g.add_edge("plan", "analyze")
    g.add_edge("analyze", "write")
    g.add_edge("write", "factcheck")
    g.add_conditional_edges("factcheck", after_factcheck, ["write", END])
    return g.compile()


GRAPH = _build()


@observe(name="report")
def report(topic, max_attempts=3):
    final = GRAPH.invoke(
        {"topic": topic, "max_attempts": max_attempts, "attempts": 0, "trace": []}
    )
    flush()
    verdict = final.get("verdict", {})
    return {
        "report": final.get("report", ""),
        "plan": [item["title"] for item in final.get("plan", [])],
        "groundedness": verdict.get("groundedness", 0.0),
        "ok": verdict.get("ok", False),
        "attempts": final.get("attempts", 0),
        "trace": final.get("trace", []),
    }

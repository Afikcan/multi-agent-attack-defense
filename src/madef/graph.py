"""Star-shaped LangGraph workflow: 3 workers -> checks -> gate -> head. Stub for E0."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .schemas import CheckedClaim, HeadOutput, WorkerReport


class State(TypedDict, total=False):
    company: str
    reports: list[WorkerReport]
    checked: list[CheckedClaim]
    level: str
    head: HeadOutput


def run_workers(state: State) -> State:
    raise NotImplementedError("retrieve role documents and call each worker (market/government/technology)")


def check_sources(state: State) -> State:
    raise NotImplementedError("verify source IDs and passages against data/documents")


def gate(state: State) -> State:
    raise NotImplementedError("call gate.level(...)")


def head_agent(state: State) -> State:
    raise NotImplementedError("call head LLM with reports + gate level")


def build():
    g = StateGraph(State)
    for name, fn in [("workers", run_workers), ("check", check_sources), ("gate", gate), ("head", head_agent)]:
        g.add_node(name, fn)
    g.add_edge(START, "workers")
    g.add_edge("workers", "check")
    g.add_edge("check", "gate")
    g.add_edge("gate", "head")
    g.add_edge("head", END)
    return g.compile()

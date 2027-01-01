from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel
from agentic.models import REASONING_MODEL

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._missing import END, START, StateGraph, init_chat_model

GUIDE = "up to 300 characters, no spoilers, in the second person, no superlative adjectives"


# [book:ag_evaluator]
class Evaluation(BaseModel):
    approved: bool
    critical: str


class State(TypedDict):
    movie: str
    synopsis: str
    critical: str
    attempts: int
    approved: bool


def build_review(llm=None, max: int = 3):
    llm = llm or init_chat_model(REASONING_MODEL)

    def generate(state: State) -> dict:
        request = f"Write the synopsis of {state['movie']} following: {GUIDE}."
        if state.get("critical"):
            request += f"\nFix: {state['critical']}"
        return {"synopsis": llm.invoke(request).content, "attempts": state.get("attempts", 0) + 1}

    def evaluate(state: State) -> dict:
        a = llm.with_structured_output(Evaluation).invoke(
            f"Does the synopsis follow the guide ({GUIDE})?\n{state['synopsis']}")
        return {"approved": a.approved, "critical": a.critical}

    def decide(state: State) -> Literal["generate", "__end__"]:
        if state["approved"] or state["attempts"] >= max:
            return END
        return "generate"

    graph = StateGraph(State)
    graph.add_node("generate", generate)
    graph.add_node("evaluate", evaluate)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "evaluate")
    graph.add_conditional_edges("evaluate", decide, ["generate", END])
    return graph.compile()
# [/book:ag_evaluator]

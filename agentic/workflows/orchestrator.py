from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from pydantic import BaseModel
from agentic.models import REASONING_MODEL

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Send
except ImportError:
    from agentic._missing import END, START, Send, StateGraph, init_chat_model


# [book:ag_orchestrator]
class Plan(BaseModel):
    movies: list[str]


class State(TypedDict):
    premieres: str
    movies: list[str]
    sections: Annotated[list[str], operator.add]
    newsletter: str


def build_newsletter(llm=None):
    llm = llm or init_chat_model(REASONING_MODEL)

    def orchestrate(state: State) -> dict:
        plan = llm.with_structured_output(Plan).invoke(
            f"Which movies among these premieres deserve a section in the newsletter?\n{state['premieres']}")
        return {"movies": plan.movies}

    def distribute(state: State) -> list[Send]:
        return [Send("write", {"movie": f}) for f in state["movies"]]

    def write(task: dict) -> dict:
        return {"sections": [llm.invoke(f"Write an inviting paragraph about {task['movie']}.").content]}

    def synthesize(state: State) -> dict:
        return {"newsletter": "\n\n".join(state["sections"])}

    graph = StateGraph(State)
    graph.add_node("orchestrate", orchestrate)
    graph.add_node("write", write)
    graph.add_node("synthesize", synthesize)
    graph.add_edge(START, "orchestrate")
    graph.add_conditional_edges("orchestrate", distribute, ["write"])
    graph.add_edge("write", "synthesize")
    graph.add_edge("synthesize", END)
    return graph.compile()
# [/book:ag_orchestrator]

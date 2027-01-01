from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field
from agentic.models import FAST_MODEL

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._missing import END, START, StateGraph, init_chat_model


# [book:ag_routing]
class State(TypedDict):
    message: str
    subject: str
    response: str


class Route(BaseModel):
    subject: Literal["exchange", "doubt", "complaint"] = Field(description="the subject of the customer's message")


def build_routing(llm=None):
    llm = llm or init_chat_model(FAST_MODEL)
    classifier = llm.with_structured_output(Route)

    def classify(state: State) -> dict:
        return {"subject": classifier.invoke(state["message"]).subject}

    def specialist(instructions: str):
        def answer(state: State) -> dict:
            return {"response": llm.invoke([("system", instructions), ("user", state["message"])]).content}
        return answer

    graph = StateGraph(State)
    graph.add_node("classify", classify)
    graph.add_node("exchange", specialist("Explain Our Cinema's showtime exchange policy."))
    graph.add_node("doubt", specialist("Answer questions about movies, showtimes and prices."))
    graph.add_node("complaint", specialist("Acknowledge the complaint and record a ticket number."))
    graph.add_edge(START, "classify")
    graph.add_conditional_edges("classify", lambda e: e["subject"],
                                ["exchange", "doubt", "complaint"])
    for no in ("exchange", "doubt", "complaint"):
        graph.add_edge(no, END)
    return graph.compile()
# [/book:ag_routing]

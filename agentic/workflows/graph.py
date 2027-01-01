from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel

try:
    from langchain.chat_models import init_chat_model
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
except ImportError:
    from agentic._missing import END, START, Command, InMemorySaver, StateGraph, init_chat_model, interrupt

from common.web import http
from agentic.models import REASONING_MODEL

CINEMA = "http://gateway.our-cinema"
LIMIT = 100.0


# [book:ag_graph]
class State(TypedDict):
    purchase_id: str
    request: str
    amount: float
    decision: str
    reason: str


class Decision(BaseModel):
    decision: Literal["reimburse", "reject"]
    reason: str


analyst = init_chat_model(REASONING_MODEL).with_structured_output(Decision)


async def analyze(e: State) -> dict:
    purchase = (await http.get(f"{CINEMA}/purchases/{e['purchase_id']}")).json()
    d = await analyst.ainvoke(f"Refund request: {e['request']}\nPurchase: {purchase}")
    return {"amount": purchase["amount"], "decision": d.decision, "reason": d.reason}


def approve(e: State) -> dict:
    response = interrupt({"purchase": e["purchase_id"], "amount": e["amount"], "reason": e["reason"]})
    return {"decision": "reimburse" if response == "approve" else "reject"}


async def reimburse(e: State) -> dict:
    await http.post(f"{CINEMA}/purchases/{e['purchase_id']}/reimbursements", json={"reason": e["reason"]})
    return {}


async def answer(e: State) -> dict:
    await http.post(f"{CINEMA}/purchases/{e['purchase_id']}/messages", json={"decision": e["decision"]})
    return {}


def follow(e: State) -> str:
    if e["decision"] == "reject":
        return "answer"
    return "approve" if e["amount"] > LIMIT else "reimburse"


g = StateGraph(State)
for no in (analyze, approve, reimburse, answer):
    g.add_node(no.__name__, no)
g.add_edge(START, "analyze")
g.add_conditional_edges("analyze", follow, ["approve", "reimburse", "answer"])
g.add_conditional_edges("approve", lambda e: "reimburse" if e["decision"] == "reimburse" else "answer",
                        ["reimburse", "answer"])
g.add_edge("reimburse", "answer")
g.add_edge("answer", END)
reimbursement = g.compile(checkpointer=InMemorySaver())


async def request(purchase_id: str, request: str):
    config = {"configurable": {"thread_id": purchase_id}}
    return await reimbursement.ainvoke({"purchase_id": purchase_id, "request": request}, config)


async def decide(purchase_id: str, response: str):
    config = {"configurable": {"thread_id": purchase_id}}
    return await reimbursement.ainvoke(Command(resume=response), config)
# [/book:ag_graph]

from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.agents.middleware import HumanInTheLoopMiddleware
    from langchain.tools import tool
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command
except ImportError:
    from agentic._missing import Command, HumanInTheLoopMiddleware, InMemorySaver, create_agent, tool

from common.web import http
from agentic.models import REASONING_MODEL

CINEMA = "http://gateway.our-cinema"


# [book:ag_tool_tasks]
@tool
async def get_purchase(purchase_id: str) -> dict:
    return (await http.get(f"{CINEMA}/purchases/{purchase_id}")).json()

@tool
async def get_exchange_policy() -> str:
    return (await http.get(f"{CINEMA}/policies/exchange")).text

@tool
async def available_seats(showtime_id: str) -> list[str]:
    return (await http.get(f"{CINEMA}/showtimes/{showtime_id}/available-seats")).json()

@tool
async def exchange_showtime(purchase_id: str, new_showtime_id: str, seats: list[str]) -> dict:
    r = await http.post(f"{CINEMA}/purchases/{purchase_id}/exchange", json={
        "showtimeId": new_showtime_id, "seats": seats}, headers={"Idempotency-Key": f"exchange-{purchase_id}"})
    return r.json()
# [/book:ag_tool_tasks]


# [book:ag_agent_tasks]
agent = create_agent(
    model=REASONING_MODEL,
    tools=[get_purchase, get_exchange_policy, available_seats, exchange_showtime],
    system_prompt="You exchange showtimes for Our Cinema's customers. Check the purchase and the policy before "
                  "proposing an exchange, and confirm the showtime and the seats with the customer.",
    middleware=[HumanInTheLoopMiddleware(interrupt_on={
        "exchange_showtime": {"allowed_decisions": ["approve", "reject"]},
        "get_purchase": False, "get_exchange_policy": False, "available_seats": False})],
    checkpointer=InMemorySaver(),
)
# [/book:ag_agent_tasks]


# [book:ag_use_tasks]
async def exchange(conversation_id: str, request: str, approve) -> str:
    config = {"configurable": {"thread_id": conversation_id}, "recursion_limit": 12}
    r = await agent.ainvoke({"messages": [{"role": "user", "content": request}]}, config=config, version="v2")
    while r.interrupts:
        requests = [a for i in r.interrupts for a in i.value["action_requests"]]
        decisions = [{"type": "approve"} if await approve(a) else
                    {"type": "reject", "message": "The customer did not confirm the exchange."} for a in requests]
        r = await agent.ainvoke(Command(resume={"decisions": decisions}), config=config, version="v2")
    return r.value["messages"][-1].content
# [/book:ag_use_tasks]

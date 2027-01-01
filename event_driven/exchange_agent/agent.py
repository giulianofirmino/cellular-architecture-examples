from __future__ import annotations

import json

from pydantic import BaseModel

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:
    from agentic._missing import AsyncPostgresSaver, create_agent, tool

from common.channels import consume, publish
from common.web import http
from agentic.models import REASONING_MODEL

CINEMA = "http://gateway.our-cinema"


# [book:ed_agent]
@tool
async def next_showtimes(movie_id: str, to_from: str) -> list[dict]:
    return (await http.get(f"{CINEMA}/movies/{movie_id}/showtimes", params={"toFrom": to_from})).json()

@tool
async def customer_preferences(customer_id: str) -> dict:
    return (await http.get(f"{CINEMA}/customers/{customer_id}/preferences")).json()


class ExchangeProposal(BaseModel):
    showtime_id: str
    message: str


def build(memory: AsyncPostgresSaver):
    return create_agent(
        model=REASONING_MODEL, tools=[next_showtimes, customer_preferences],
        response_format=ExchangeProposal,
        checkpointer=memory,
        system_prompt="A showtime was canceled. Among the next showtimes of the same movie, choose the one that "
                      "best serves the customer, and write a short message offering the exchange.")
# [/book:ed_agent]


# [book:ed_agent_react]
def receive(agent):
    @consume("movie-management.outbound")
    async def on_receive(event):
        if event["type"] != "ShowtimeCanceled":
            return
        d = event["data"]
        for purchase in d["purchases"]:
            config = {"configurable": {"thread_id": f'{event["id"]}:{purchase["purchaseId"]}'}}
            state = await agent.aget_state(config)
            if "structured_response" not in state.values:
                await agent.ainvoke({"messages": [{"role": "user", "content": json.dumps(
                    {"movieId": d["movieId"], "start": d["start"], "customerId": purchase["customerId"]})}]},
                    config=config)
                state = await agent.aget_state(config)
            proposal = state.values["structured_response"]
            await publish("exchanges.outbound", {
                "kind": "answer", "type": "ShowtimeExchangeProposal", "id": config["configurable"]["thread_id"],
                "correlationid": purchase["purchaseId"],
                "data": {"customerId": purchase["customerId"], "purchaseId": purchase["purchaseId"],
                         "showtimeId": proposal.showtime_id, "text": proposal.message}},
                key=purchase["purchaseId"])
# [/book:ed_agent_react]

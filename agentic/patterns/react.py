from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:
    from agentic._missing import create_agent, tool

from common.web import http
from agentic.models import REASONING_MODEL

CINEMA = "http://gateway.our-cinema"


# [book:ag_react]
@tool
async def fetch_showtimes(movie: str, day: str) -> list[dict]:
    return (await http.get(f"{CINEMA}/showtimes", params={"movie": movie, "day": day})).json()

@tool
async def available_seats(showtime_id: str) -> int:
    return (await http.get(f"{CINEMA}/showtimes/{showtime_id}/available-seats")).json()["total"]


agent = create_agent(REASONING_MODEL, tools=[fetch_showtimes, available_seats],
                      system_prompt="Answer about Our Cinema's showtimes by consulting the tools.")


async def answer(question: str) -> str:
    r = await agent.ainvoke({"messages": [{"role": "user", "content": question}]},
                             config={"recursion_limit": 8})
    return r["messages"][-1].content
# [/book:ag_react]

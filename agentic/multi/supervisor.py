from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:
    from agentic._missing import create_agent, tool

from agentic.single.conversation import fetch_movies
from agentic.single.tasks import available_seats, get_purchase, exchange_showtime
from agentic.models import REASONING_MODEL, FAST_MODEL


# [book:ag_supervisor]
recommendation = create_agent(model=FAST_MODEL, tools=[fetch_movies],
                            system_prompt="Recommend movies now showing based on the synopses.")
sales = create_agent(model=REASONING_MODEL, tools=[get_purchase, available_seats, exchange_showtime],
                      system_prompt="Resolve purchases and showtime exchanges, always confirming with the customer.")

@tool("recommend_movies", description="Recommends movies now showing for the customer's request.")
def call_recommendation(request: str) -> str:
    r = recommendation.invoke({"messages": [{"role": "user", "content": request}]})
    return r["messages"][-1].content

@tool("resolve_purchase", description="Looks up or changes a customer's purchase.")
def call_sales(request: str) -> str:
    r = sales.invoke({"messages": [{"role": "user", "content": request}]})
    return r["messages"][-1].content

supervisor = create_agent(
    model=REASONING_MODEL, tools=[call_recommendation, call_sales],
    system_prompt="You coordinate Our Cinema's customer service: understand the request, delegate each part "
                  "to the right specialist and combine the answers into a single short one.")
# [/book:ag_supervisor]

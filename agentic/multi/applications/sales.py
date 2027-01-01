from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:
    from agentic._missing import InMemorySaver, create_agent

from agentic.single.tasks import available_seats, get_purchase, exchange_showtime
from common.web import Request, app, json
from agentic.models import REASONING_MODEL


# [book:ag_multiapp_sales]
sales = create_agent(model=REASONING_MODEL, tools=[get_purchase, available_seats, exchange_showtime],
                      system_prompt="Resolve purchases and showtime exchanges, always confirming with the customer.",
                      checkpointer=InMemorySaver())


@app.post("/agent/messages")
async def receive(req: Request):
    m = req.json()
    r = await sales.ainvoke({"messages": [{"role": "user", "content": m["text"]}]},
                             config={"configurable": {"thread_id": m["conversation_id"]}})
    return json({"text": r["messages"][-1].content})


CARD = {
    "name": "Sales", "version": "1.3.0",
    "description": "Resolves Our Cinema's purchases and showtime exchanges.",
    "url": "http://sales-agent.our-cinema/agent/messages",
    "skills": [{"id": "resolve-purchase", "name": "Resolve purchase",
                "description": "Looks up or changes a customer's purchase, confirming with them before exchanging.",
                "tags": ["purchases", "exchanges"], "examples": ["I want to exchange my Saturday showtime"]}],
}


@app.get("/.well-known/agent-card.json")
async def card(req: Request):
    return json(CARD)
# [/book:ag_multiapp_sales]

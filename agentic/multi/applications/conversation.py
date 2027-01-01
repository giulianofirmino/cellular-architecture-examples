from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:
    from agentic._missing import InMemorySaver, create_agent

from common.web import http
from agentic.models import REASONING_MODEL

OPERATION = "http://operation-agent.our-cinema"


# [book:ag_multiapp_conversation]
scheduler = create_agent(REASONING_MODEL, tools=[], checkpointer=InMemorySaver(),
                           system_prompt="You propose Our Cinema's weekly schedule and adjust it "
                                         "to each constraint the operation points out.")


async def propose(text: str, conversation: str) -> str:
    r = await scheduler.ainvoke({"messages": [{"role": "user", "content": text}]},
                                  config={"configurable": {"thread_id": conversation}})
    return r["messages"][-1].content


async def build_grade(week: str, rounds: int = 6) -> str:
    conversation = f"grade:{week}"
    proposal = await propose(f"Build the weekly schedule for {week}.", conversation)
    for _ in range(rounds):
        r = await http.post(f"{OPERATION}/agent/messages", json={"conversation_id": conversation, "text": proposal})
        response = r.json()["text"]
        if "APPROVED" in response:
            return proposal
        proposal = await propose(f"The operation answered: {response}", conversation)
    raise RuntimeError(f"no agreement in {rounds} rounds; the grid goes to a person")
# [/book:ag_multiapp_conversation]

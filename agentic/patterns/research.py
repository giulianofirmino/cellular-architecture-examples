from __future__ import annotations

import asyncio

from pydantic import BaseModel

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
    from langchain.tools import tool
except ImportError:
    from agentic._missing import create_agent, init_chat_model, tool

from common.web import http
from agentic.models import PLANNING_MODEL, REASONING_MODEL

PAYLOAD = "http://payload.our-cinema"


# [book:ag_research]
@tool
async def get_sales(sql_question: str) -> list[dict]:
    return (await http.post(f"{PAYLOAD}/sales-per-showtime/queries", json={"sql": sql_question})).json()


class Questions(BaseModel):
    questions: list[str]


planner = init_chat_model(PLANNING_MODEL).with_structured_output(Questions)
researcher = create_agent(REASONING_MODEL, tools=[get_sales],
                           system_prompt="Answer with numbers and cite the query you used.")
writer = init_chat_model(PLANNING_MODEL)


async def search(theme: str) -> str:
    plan = await planner.ainvoke(f"Which questions answer: {theme}? Five at most.")
    responses = await asyncio.gather(*[
        researcher.ainvoke({"messages": [{"role": "user", "content": p}]}) for p in plan.questions])
    findings = "\n".join(r["messages"][-1].content for r in responses)
    report = await writer.ainvoke(f"Write a report on {theme}, citing the queries:\n{findings}")
    return report.content
# [/book:ag_research]

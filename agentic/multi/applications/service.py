from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import ToolRuntime, tool
except ImportError:
    from agentic._missing import ToolRuntime, create_agent, tool

from common.web import http
from agentic.models import REASONING_MODEL

SALES = "http://sales-agent.our-cinema"
RECOMMENDATION = "http://recommendation-agent.our-cinema"


# [book:ag_multiapp_service]
async def remote_agent(url: str):
    card = (await http.get(f"{url}/.well-known/agent-card.json")).json()
    skill = card["skills"][0]

    @tool(skill["id"].replace("-", "_"), description=skill["description"])
    async def call(request: str, runtime: ToolRuntime) -> str:
        conversation = runtime.config["configurable"]["thread_id"]
        r = await http.post(card["url"], json={"conversation_id": conversation, "text": request}, timeout=60)
        return r.json()["text"]
    return call


async def build_supervisor():
    return create_agent(
        model=REASONING_MODEL,
        tools=[await remote_agent(SALES), await remote_agent(RECOMMENDATION)],
        system_prompt="You coordinate Our Cinema's customer service: understand the request, delegate each part "
                      "to the right specialist and combine the answers into a single short one.")
# [/book:ag_multiapp_service]

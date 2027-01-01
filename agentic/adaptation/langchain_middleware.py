from __future__ import annotations

import json
from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
    from langchain.agents.middleware import AgentMiddleware
    from langchain.messages import ToolMessage
    from langchain_core.tools import StructuredTool
    from langgraph.types import interrupt
except ImportError:
    from agentic._missing import Missing, StructuredTool, ToolMessage, create_agent, interrupt
    AgentMiddleware = object


# [book:ad_middleware]
class RemoteActions(AgentMiddleware):
    def __init__(self, remote: set[str]):
        super().__init__()
        self.remote = remote

    async def awrap_tool_call(self, request, handler):
        call = request.tool_call
        if call["name"] not in self.remote:
            return await handler(request)
        result = interrupt({"action": call["name"], "input": call["args"]})
        return ToolMessage(content=json.dumps(result, ensure_ascii=False), tool_call_id=call["id"])


def contract_tools(contracts: list[dict]) -> list:
    def without_body(**_):
        raise RuntimeError("remote action: the RemoteActions middleware should have paused the agent")
    return [StructuredTool.from_function(func=without_body, name=c["name"], description=c["description"],
                                         args_schema=c["input_schema"]) for c in contracts]


def build(contracts: list[dict], queries: list, memory):
    remote = contract_tools(contracts)
    return create_agent(model=REASONING_MODEL, tools=[*queries, *remote], checkpointer=memory,
                        middleware=[RemoteActions({c["name"] for c in contracts})],
                        system_prompt="You serve Our Cinema's customers, in English and in a few sentences.")
# [/book:ad_middleware]

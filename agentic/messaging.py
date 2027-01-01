from __future__ import annotations

from typing import Awaitable, Callable

try:
    from langchain_core.tools import StructuredTool
    from langgraph.types import Command, interrupt
except ImportError:
    from agentic._missing import Command, StructuredTool, interrupt

Send = Callable[[str, dict, str], Awaitable[None]]


# [book:ag_msg_action]
def async_action(name: str, description: str, schema: dict) -> StructuredTool:
    def request(**input) -> dict:
        return interrupt({"action": name, "input": input})
    return StructuredTool.from_function(func=request, name=name, description=description, args_schema=schema)
# [/book:ag_msg_action]


# [book:ag_msg_execution]
class Execution:
    def __init__(self, agent, send: Send):
        self.agent, self.send = agent, send

    async def start(self, conversation: str, message: str) -> str | None:
        return await self._follow(conversation, {"messages": [{"role": "user", "content": message}]})

    async def resume(self, correlation: str, result: dict) -> str | None:
        conversation, pause = correlation.rsplit(":", 1)
        return await self._follow(conversation, Command(resume={pause: result}))

    async def wait(self, correlation: str) -> bool:
        conversation, _, pause = correlation.rpartition(":")
        if not conversation:
            return False
        state = await self.agent.aget_state({"configurable": {"thread_id": conversation}})
        return any(i.id == pause for i in state.interrupts)

    async def _follow(self, conversation: str, input) -> str | None:
        config = {"configurable": {"thread_id": conversation}, "recursion_limit": 12}
        r = await self.agent.ainvoke(input, config=config)
        pauses = r.get("__interrupt__", [])
        for p in pauses:
            await self.send(p.value["action"], p.value["input"], f"{conversation}:{p.id}")
        return None if pauses else r["messages"][-1].content
# [/book:ag_msg_execution]

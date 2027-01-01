from __future__ import annotations

from typing import Protocol

from agentic.messaging import Execution


# [book:ad_output]
class Output(Protocol):
    async def action(self, name: str, input: dict, correlation: str) -> None: ...
    async def response(self, conversation: str, text: str) -> None: ...
    async def deadline(self, correlation: str, seconds: float) -> None: ...
# [/book:ad_output]


# [book:ad_consumer]
class AgentConsumer:
    def __init__(self, execution: Execution, output: Output, views, deadline: float = 60):
        self.execution, self.output, self.views, self.deadline = execution, output, views, deadline
        execution.send = self._send

    async def _send(self, action: str, input: dict, correlation: str) -> None:
        await self.output.action(action, input, correlation)
        await self.output.deadline(correlation, self.deadline)

    async def receive(self, msg: dict) -> None:
        if not await self.views.first_turn(msg["id"]):
            return
        if msg["kind"] == "question":
            conversation = msg["correlationid"]
            text = await self.execution.start(conversation, msg["data"]["text"])
        elif await self.execution.wait(msg["correlationid"]):
            conversation = msg["correlationid"].rpartition(":")[0]
            result = ({"type": "WithoutReturn"} if msg["type"] == "DeadlineExceeded"
                         else {"type": msg["type"], "nature": msg["kind"], **msg["data"]})
            text = await self.execution.resume(msg["correlationid"], result)
        else:
            return
        if text:
            await self.output.response(conversation, text)
# [/book:ad_consumer]

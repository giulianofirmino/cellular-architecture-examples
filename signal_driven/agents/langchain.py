from __future__ import annotations

try:
    from langchain.agents import create_agent
except ImportError:
    from agentic._missing import create_agent

from agentic.messaging import Execution, async_action
from signals import Signal, SignalClient
from agentic.models import REASONING_MODEL


# [book:sd_langchain]
def build(signals: SignalClient, memory) -> Execution:
    actions = {a["name"]: a for a in signals.actions}
    tools = [async_action(a["name"], a["description"], a["input_schema"]) for a in actions.values()]
    agent = create_agent(model=REASONING_MODEL, tools=tools, checkpointer=memory,
                          system_prompt="You serve Our Cinema's customers, in English and in a few sentences.")

    async def send(action: str, input: dict, correlation: str) -> None:
        await signals.emit(Signal.command(action, correlationid=correlation, data=input))

    execution = Execution(agent, send)

    async def resume(s: Signal) -> None:
        conversation = s.correlationid.rsplit(":", 1)[0]
        if text := await execution.resume(s.correlationid, {"type": s.type, "nature": s.kind, **s.data}):
            await signals.emit(Signal.answer("CustomerServiceAnswer", correlationid=conversation,
                                             data={"text": text}))

    for produced in {p for a in actions.values() for p in a["produces"]}:
        signals.on(produced, resume)
    return execution
# [/book:sd_langchain]


# [book:sd_langchain_receive]
def receive(signals: SignalClient, execution: Execution) -> None:
    async def ask(p: Signal) -> None:
        if text := await execution.start(p.correlationid, p.get("text")):
            await signals.emit(Signal.answer("CustomerServiceAnswer", correlationid=p.correlationid,
                                             data={"text": text}))
    signals.on("CustomerServiceQuestion", ask)
    signals.start()
# [/book:sd_langchain_receive]

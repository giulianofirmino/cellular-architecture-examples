import asyncio
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import agentic.messaging as m  # noqa: E402


class FakeAgent:
    def __init__(self):
        self.state = {}

    async def ainvoke(self, input, config):
        conversation = config["configurable"]["thread_id"]
        if isinstance(input, dict):
            self.state[conversation] = "waiting"
            return {"__interrupt__": [SimpleNamespace(id="p1", value={"action": "ExchangeShowtime", "input": {"purchaseId": "c1"}})]}
        result = input.resume["p1"]
        return {"messages": [SimpleNamespace(content=f"Ready: {result['type']}")]}


class FakeCommand:
    def __init__(self, resume=None):
        self.resume = resume


async def main():
    m.Command = FakeCommand
    sent = []
    async def send(action, input, correlation):
        sent.append((action, input, correlation))
    execution = m.Execution(FakeAgent(), send)
    assert await execution.start("conv-1", "I want to exchange the showtime") is None
    assert sent == [("ExchangeShowtime", {"purchaseId": "c1"}, "conv-1:p1")]
    print("  ok · the tool pauses the agent, and the action goes out as a message with the conversation and the pause in the correlation")
    text = await execution.resume("conv-1:p1", {"type": "ShowtimeExchanged"})
    assert text == "Ready: ShowtimeExchanged"
    print("  ok · the result resumes the same conversation, and the agent finishes the answer")


asyncio.run(main())
print("all tests passed")


async def consumer():
    from agentic.adaptation.base import AgentConsumer

    class AgentWithState(FakeAgent):
        async def aget_state(self, config):
            paused = self.state.get(config["configurable"]["thread_id"]) == "waiting"
            return SimpleNamespace(interrupts=[SimpleNamespace(id="p1")] if paused else [])

        async def ainvoke(self, input, config):
            r = await super().ainvoke(input, config)
            if not isinstance(input, dict):
                self.state[config["configurable"]["thread_id"]] = "end"
            return r

    class Output:
        def __init__(self):
            self.actions, self.responses, self.deadlines = [], [], []
        async def action(self, name, input, correlation): self.actions.append((name, correlation))
        async def response(self, conversation, text): self.responses.append((conversation, text))
        async def deadline(self, correlation, seconds): self.deadlines.append(correlation)

    class Views:
        def __init__(self): self.ids = set()
        async def first_turn(self, i):
            new = i not in self.ids; self.ids.add(i); return new

    output = Output()
    c = AgentConsumer(m.Execution(AgentWithState(), None), output, Views())
    question = {"id": "m1", "kind": "question", "type": "CustomerServiceQuestion", "correlationid": "conv-2",
                "data": {"text": "I want to exchange"}}
    await c.receive(question)
    await c.receive(question)
    assert output.actions == [("ExchangeShowtime", "conv-2:p1")] and output.deadlines == ["conv-2:p1"]
    print("  ok · the question starts the agent, the action goes out through the Output with a deadline, and the redelivery is ignored")
    await c.receive({"id": "m2", "kind": "event", "type": "ShowtimeExchanged", "correlationid": "conv-2:p1", "data": {}})
    assert output.responses == [("conv-2", "Ready: ShowtimeExchanged")]
    await c.receive({"id": "m3", "kind": "event", "type": "DeadlineExceeded", "correlationid": "conv-2:p1", "data": {}})
    assert len(output.responses) == 1
    print("  ok · the result resumes and answers; a deadline that arrives after a closed pause is discarded")


asyncio.run(consumer())
print("consumer: all tests passed")

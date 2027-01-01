from __future__ import annotations

import json

from signal_driven.agents.tools import Tools
from signal_driven.agents.llm import chat
from signals import Signal, SignalClient


# [book:sd_recommend]
SYSTEM = ("You recommend movies now showing. Check the schedule before recommending, suggest only "
           "showtimes that exist and explain the choice in a few sentences.")

class Recommend:
    def __init__(self, signals: SignalClient, tools: Tools):
        self.signals, self.tools = signals, tools

    async def execute(self, question: Signal) -> None:
        messages = [{"role": "user", "content": json.dumps(question.data, ensure_ascii=False)}]
        text = await chat(SYSTEM, messages, self.tools, question.correlationid)
        await self.signals.emit(Signal.answer("MovieRecommendationAnswer", correlationid=question.correlationid,
                                              data={"response": text}))
# [/book:sd_recommend]

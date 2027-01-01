from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from agentic.models import FAST_MODEL

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._missing import init_chat_model


# [book:ag_reactive]
class Rating(BaseModel):
    sentiment: Literal["positive", "neutral", "negative"]
    spoiler: bool


model = init_chat_model(FAST_MODEL).with_structured_output(Rating)


async def classify(evaluation: str) -> Rating:
    return await model.ainvoke([
        {"role": "system", "content": "Classify the sentiment of the movie review and say whether it reveals the plot."},
        {"role": "user", "content": evaluation}])
# [/book:ag_reactive]

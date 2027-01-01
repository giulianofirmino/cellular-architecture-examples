from __future__ import annotations

import asyncio

from pydantic import BaseModel
from agentic.models import FAST_MODEL

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._missing import init_chat_model


# [book:ag_paralelizacao]
class Verdict(BaseModel):
    rejected: bool
    reason: str


verifier = init_chat_model(FAST_MODEL).with_structured_output(Verdict)
CRITERIA = {"offense": "contains offensive language or hate speech",
             "spoiler": "reveals the ending or a surprise in the movie",
             "spam": "is advertising or does not talk about the movie"}


async def verify(criterion: str, evaluation: str) -> Verdict:
    return await verifier.ainvoke(f"Does the review {CRITERIA[criterion]}? Review: {evaluation}")


async def moderate(evaluation: str) -> dict:
    verdicts = await asyncio.gather(*(verify(c, evaluation) for c in CRITERIA))
    rejections = {c: v.reason for c, v in zip(CRITERIA, verdicts) if v.rejected}
    return {"publish": not rejections, "reasons": rejections}
# [/book:ag_paralelizacao]

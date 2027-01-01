from __future__ import annotations

from operator import itemgetter
from agentic.models import FAST_MODEL

try:
    from langchain.chat_models import init_chat_model
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
except ImportError:
    from agentic._missing import ChatPromptTemplate, StrOutputParser, init_chat_model


# [book:ag_pipeline]
model = init_chat_model(FAST_MODEL)

summarize = (ChatPromptTemplate.from_template("Summarize what the audience praises in these reviews: {evaluations}")
           | model | StrOutputParser())

promote = ({"summary": summarize, "movie": itemgetter("movie")}
            | ChatPromptTemplate.from_template("Write the promotional text for {movie}, highlighting: {summary}")
            | model | StrOutputParser())


async def promotion_text(movie: str, evaluations: list[str]) -> str:
    return await promote.ainvoke({"movie": movie, "evaluations": evaluations})
# [/book:ag_pipeline]

from __future__ import annotations

import asyncio

try:
    from langchain_cohere import CohereRerank
except ImportError:
    from agentic._missing import CohereRerank

from common.web import http


# [book:ag_base_federated]
BASES = {"synopses": "http://knowledge.movie-management",
         "policies": "http://knowledge.service"}
reorderer = CohereRerank(model="rerank-v3.5", top_n=5)


async def get(question: str, profile: str, collections: list[str]) -> list[dict]:
    responses = await asyncio.gather(*(
        http.post(f"{BASES[c]}/queries", json={"question": question, "profile": profile, "limit": 5})
        for c in collections))
    passages = [t for r in responses for t in r.json()["passages"]]
    order = await reorderer.arerank([t["text"] for t in passages], question)
    return [passages[o["index"]] for o in order]
# [/book:ag_base_federated]

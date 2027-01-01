from __future__ import annotations

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._missing import init_chat_model

from common.web import http
from agentic.models import FAST_MODEL

KNOWLEDGE = "http://knowledge.our-cinema"


# [book:ag_rag_use]
model = init_chat_model(FAST_MODEL)

INSTRUCTIONS = ("Answer the Our Cinema customer's question only from the passages and cite the source of "
              "each piece of information in brackets. If the answer is not in the passages, say you do not know.")


async def retrieve(question: str, profile: str) -> list[dict]:
    r = await http.post(f"{KNOWLEDGE}/queries", json={
        "question": question, "collections": ["synopses", "policies"], "profile": profile, "limit": 5})
    return r.json()["passages"]


async def answer(question: str, profile: str = "customer") -> str:
    passages = await retrieve(question, profile)
    if not passages:
        return "I could not find that information. Shall I call someone from customer service?"
    context = "\n\n".join(f"[{t['origin']}] {t['text']}" for t in passages)
    r = await model.ainvoke([{"role": "system", "content": INSTRUCTIONS},
                              {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"}])
    return r.content
# [/book:ag_rag_use]

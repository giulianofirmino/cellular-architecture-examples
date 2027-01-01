from __future__ import annotations

from typing import Protocol


class Embeddings(Protocol):
    async def documents(self, texts: list[str]) -> list[list[float]]: ...
    async def question(self, text: str) -> list[float]: ...


class Base(Protocol):
    async def replace(self, id: str, passages: list[str], vectors: list[list[float]]) -> None: ...
    async def nearest(self, vector: list[float], k: int) -> list[dict]: ...


# [book:kc_passages]
def split_in_passages(text: str, max: int = 800) -> list[str]:
    passages, current = [], []
    for p in (p.strip() for p in text.split("\n\n")):
        if not p:
            continue
        if current and len("\n\n".join(current + [p])) > max:
            passages.append("\n\n".join(current))
            current = []
        current.append(p)
    return passages + (["\n\n".join(current)] if current else [])
# [/book:kc_passages]


# [book:knowledge]
class Index:
    # [omit]
    def __init__(self, embeddings: Embeddings, base: Base):
        self.embeddings, self.base = embeddings, base

    # [/omit]
    async def execute(self, id: str, text: str) -> None:
        passages = split_in_passages(text)
        await self.base.replace(id, passages, await self.embeddings.documents(passages))


class Fetch:
    # [omit]
    def __init__(self, embeddings: Embeddings, base: Base, k: int = 4, min: float = 0.5):
        self.embeddings, self.base, self.k, self.min = embeddings, base, k, min

    # [/omit]
    async def execute(self, question: str) -> list[dict]:
        vector = await self.embeddings.question(question)
        return [t for t in await self.base.nearest(vector, self.k)
                if t["similarity"] >= self.min]
# [/book:knowledge]

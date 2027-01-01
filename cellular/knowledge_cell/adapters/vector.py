from __future__ import annotations

import os

try:
    import numpy as np
    import voyageai
except ImportError:
    from common.pending import pending
    np = pending("numpy", "pip install numpy")
    voyageai = pending("voyageai", "pip install voyageai")

MODEL = os.environ.get("EMBEDDINGS_MODEL", "voyage-3.5")


# [book:kc_embeddings]
class EmbeddingsVoyage:
    def __init__(self, customer=None):
        self.customer = customer or voyageai.AsyncClient()

    async def documents(self, texts: list[str]) -> list[list[float]]:
        return (await self.customer.embed(texts, model=MODEL, input_type="document")).embeddings

    async def question(self, text: str) -> list[float]:
        return (await self.customer.embed([text], model=MODEL, input_type="query")).embeddings[0]
# [/book:kc_embeddings]


# [book:kc_pgvector]
class BaseVector:
    def __init__(self, connection):
        self.db = connection

    async def replace(self, id: str, passages: list[str], vectors: list[list[float]]) -> None:
        async with self.db.transaction():
            await self.db.execute("DELETE FROM passages WHERE document = $1", id)
            await self.db.executemany(
                "INSERT INTO passages (document, order, text, embedding) VALUES ($1, $2, $3, $4)",
                [(id, i, t, np.array(v)) for i, (t, v) in enumerate(zip(passages, vectors))])

    async def nearest(self, vector: list[float], k: int) -> list[dict]:
        lines = await self.db.fetch(
            "SELECT document, text, 1 - (embedding <=> $1) AS similarity"
            "  FROM passages ORDER BY embedding <=> $1 LIMIT $2", np.array(vector), k)
        return [dict(l) for l in lines]
# [/book:kc_pgvector]

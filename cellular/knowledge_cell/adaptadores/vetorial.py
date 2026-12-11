"""As portas da Knowledge Cell: o modelo de embeddings da Voyage AI e o banco vetorial no PostgreSQL com pgvector."""
from __future__ import annotations

import os

try:
    import numpy as np
    import voyageai                                     # pip install voyageai
except ImportError:
    from comum.pendente import pendente
    np = pendente("numpy", "pip install numpy")
    voyageai = pendente("voyageai", "pip install voyageai")

MODELO = os.environ.get("EMBEDDINGS_MODEL", "voyage-3.5")   # o modelo é configuração; 1024 dimensões


# [livro:kc_embeddings]
class EmbeddingsVoyage:
    def __init__(self, cliente=None):
        self.cliente = cliente or voyageai.AsyncClient()       # a chave vem de VOYAGE_API_KEY

    async def de_documentos(self, textos: list[str]) -> list[list[float]]:
        return (await self.cliente.embed(textos, model=MODELO, input_type="document")).embeddings

    async def de_pergunta(self, texto: str) -> list[float]:
        return (await self.cliente.embed([texto], model=MODELO, input_type="query")).embeddings[0]
# [/livro:kc_embeddings]


# [livro:kc_pgvector]
class BaseVetorial:
    def __init__(self, conexao):
        self.db = conexao                                      # asyncpg, com pgvector.asyncpg.register_vector

    async def substituir(self, id: str, trechos: list[str], vetores: list[list[float]]) -> None:
        async with self.db.transaction():
            await self.db.execute("DELETE FROM trechos WHERE documento = $1", id)
            await self.db.executemany(
                "INSERT INTO trechos (documento, ordem, texto, embedding) VALUES ($1, $2, $3, $4)",
                [(id, i, t, np.array(v)) for i, (t, v) in enumerate(zip(trechos, vetores))])

    async def mais_proximos(self, vetor: list[float], k: int) -> list[dict]:
        linhas = await self.db.fetch(
            "SELECT documento, texto, 1 - (embedding <=> $1) AS similaridade"   # <=>: distância de cosseno
            "  FROM trechos ORDER BY embedding <=> $1 LIMIT $2", np.array(vetor), k)
        return [dict(l) for l in linhas]
# [/livro:kc_pgvector]

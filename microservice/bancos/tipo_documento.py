"""Documento no MongoDB: o filme e as suas sessões lidos e alterados como um agregado."""
from __future__ import annotations

from comum.pendente import pendente

filmes = pendente("filmes", "coleção filmes do MongoDB (motor)")


# [livro:db_documento]
async def sessoes_imax_de_hoje(inicio: str, fim: str) -> list[dict]:
    """Um único documento traz o filme e as sessões; não há junção."""
    return await filmes.find(
        {"sessoes": {"$elemMatch": {"sala": "IMAX", "inicio": {"$gte": inicio, "$lt": fim}}}},
        {"titulo": 1, "classificacao": 1, "sessoes.$": 1},
    ).to_list(50)


async def programar_sessao(filme_id: str, sessao: dict) -> None:
    """A alteração de um documento é atômica: a sessão entra no agregado de uma vez."""
    await filmes.update_one({"_id": filme_id}, {"$push": {"sessoes": sessao}})
# [/livro:db_documento]

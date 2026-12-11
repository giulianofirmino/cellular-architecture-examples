"""Busca no OpenSearch: os filmes por texto, com tolerância a erros de digitação e relevância."""
from __future__ import annotations

from comum.pendente import pendente

busca = pendente("busca", "cliente assíncrono do OpenSearch")


# [livro:db_busca]
async def buscar_filmes(texto: str) -> list[dict]:
    r = await busca.search(index="filmes", body={
        "query": {"multi_match": {
            "query": texto,                                      # "planeta imax", ou mesmo "planeta imx"
            "fields": ["titulo^3", "elenco^2", "sinopse"],       # o título pesa mais que a sinopse
            "fuzziness": "AUTO"}},                               # tolera erros de digitação
        "highlight": {"fields": {"sinopse": {}}}})                 # o trecho que casou, para exibir
    return [{"filme": h["_id"], "relevancia": h["_score"], **h["_source"]} for h in r["hits"]["hits"]]
# [/livro:db_busca]

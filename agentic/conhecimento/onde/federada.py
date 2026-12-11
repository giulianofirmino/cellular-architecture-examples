"""Bases federadas: cada contexto tem o seu serviço de conhecimento, e a consulta combina os resultados."""
from __future__ import annotations

import asyncio

try:
    from langchain_cohere import CohereRerank
except ImportError:
    from agentic._ausente import CohereRerank

from comum.web import http


# [livro:ag_base_federada]
BASES = {"sinopses": "http://conhecimento.gestao-filmes",      # a Gestão de Filmes indexa as sinopses
         "politicas": "http://conhecimento.atendimento"}       # o Atendimento indexa as políticas
reordenador = CohereRerank(model="rerank-v3.5", top_n=5)


async def consultar(pergunta: str, perfil: str, colecoes: list[str]) -> list[dict]:
    respostas = await asyncio.gather(*(
        http.post(f"{BASES[c]}/consultas", json={"pergunta": pergunta, "perfil": perfil, "limite": 5})
        for c in colecoes))                                     # pergunta às bases relevantes, em paralelo
    trechos = [t for r in respostas for t in r.json()["trechos"]]
    # as notas de bases diferentes não se comparam: um reordenador decide a ordem final
    ordem = await reordenador.arerank([t["texto"] for t in trechos], pergunta)
    return [trechos[o["index"]] for o in ordem]
# [/livro:ag_base_federada]

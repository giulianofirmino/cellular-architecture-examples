"""A mesma consulta, as sessões de um filme, em REST: servidor e cliente."""
from __future__ import annotations

import time

from comum.web import app, http, json, resposta

GESTAO_FILMES = "http://gestao-filmes.nossocinema.internal"


# [livro:rd_rest_servidor]
def rotas(gestao_filmes):
    @app.get("/filmes/{filme_id}/sessoes")
    async def listar_sessoes(req, filme_id: str):
        prazo = int(req.headers.get("X-Request-Deadline", 0)) / 1000      # o prazo é um header combinado
        if prazo and time.time() >= prazo:
            return resposta(504)                                          # quem chamou já desistiu
        sessoes = await gestao_filmes.listar(filme_id, req.query["data"],
                                           correlacao=req.headers.get("X-Correlation-Id"))
        return json([{"id": s.id, "sala": s.sala, "inicio": s.inicio, "preco": s.preco} for s in sessoes])
# [/livro:rd_rest_servidor]


# [livro:rd_rest_cliente]
async def listar_sessoes(filme_id: str, data: str, correlacao: str, prazo: float) -> list[dict]:
    restante = prazo - time.time()                                        # o timeout é calculado a cada salto
    r = await http.get(f"{GESTAO_FILMES}/filmes/{filme_id}/sessoes", params={"data": data}, timeout=restante,
                       headers={"X-Correlation-Id": correlacao, "X-Request-Deadline": str(int(prazo * 1000)),
                                "Accept": "application/json"})
    r.raise_for_status()
    return r.json()                                                       # JSON lido e validado à mão
# [/livro:rd_rest_cliente]

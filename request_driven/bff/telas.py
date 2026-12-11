"""Requisições centralizadas ou apartadas: a mesma tela de sessões servida pelo BFF de duas formas."""
from __future__ import annotations

import asyncio

from comum.web import Requisicao, app, http, json, resposta

GESTAO_DE_FILMES = "http://gestao-filmes.nossocinema.internal"    # cinemas, formatos e sessões


# [livro:bff_centralizada]
@app.get("/v1/telas/sessoes")                                # uma requisição devolve a tela inteira
async def tela_de_sessoes(req: Requisicao):
    cinemas, formatos, sessoes = await asyncio.gather(
        http.get(f"{GESTAO_DE_FILMES}/v1/cinemas", params={"cidade": req.query["cidade"]}),
        http.get(f"{GESTAO_DE_FILMES}/v1/formatos"),
        http.get(f"{GESTAO_DE_FILMES}/v1/sessoes", params=req.query))
    return json({"combos": {"cinemas": cinemas.json(), "formatos": formatos.json()}, "sessoes": sessoes.json()})
# [/livro:bff_centralizada]


# [livro:bff_apartadas]
@app.get("/v1/cinemas")                                      # cada componente da tela pede o seu
async def cinemas(req: Requisicao):
    r = await http.get(f"{GESTAO_DE_FILMES}/v1/cinemas", params={"cidade": req.query["cidade"]})
    return resposta(200, r.json(), {"Cache-Control": "max-age=3600"})   # muda pouco: uma hora de cache


@app.get("/v1/sessoes")
async def sessoes(req: Requisicao):
    r = await http.get(f"{GESTAO_DE_FILMES}/v1/sessoes", params=req.query)
    return resposta(200, r.json(), {"Cache-Control": "max-age=60"})     # muda a cada venda
# [/livro:bff_apartadas]

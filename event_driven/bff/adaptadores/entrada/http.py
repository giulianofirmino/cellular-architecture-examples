"""Entradas do BFF do site em Event-Driven: a API da tela e a Projection, que lê o `.inbound`."""
from __future__ import annotations

from comum.kafka import consumidor
from comum.web import app, json

from ...aplicacao.acompanhar import Acompanhar, Comprar, Projetar


def rotas(comprar: Comprar, acompanhar: Acompanhar):
    # [livro:novo_bff_comprar]
    @app.post("/compras")
    async def criar(req):
        return json(await comprar.executar(req.json()), status=202)

    @app.get("/compras/{id}")
    async def compra(req):
        return json(await acompanhar.executar(req.params["id"]))       # já no formato da tela
    # [/livro:novo_bff_comprar]


# [livro:novo_bff_projection]
async def projection(projetar: Projetar):
    async for msg in consumidor("bff.inbound", grupo="site-bff"):      # só o que a interface precisa
        await projetar.executar(msg.value)
# [/livro:novo_bff_projection]

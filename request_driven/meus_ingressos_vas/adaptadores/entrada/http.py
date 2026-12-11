"""Entrada HTTP do VAS Meus Ingressos. A consulta é a própria aplicação: não há regra a coordenar."""
from __future__ import annotations

from comum.web import app, json

from ..saida.postgres import MeusIngressosPostgres


def rotas(meus_ingressos: MeusIngressosPostgres):
    # [livro:36]
    @app.get("/compras")
    async def compras_do_cliente(req):
        return json(await meus_ingressos.emitidas_do_cliente(req.cliente_id))
    # [/livro:36]

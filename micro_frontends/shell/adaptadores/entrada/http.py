"""Entrada HTTP do shell: a página da sessão, montada no servidor."""
from __future__ import annotations

from comum.web import app, html
from micro_frontends.shell.aplicacao.compor_pagina import ComporPaginaDaSessao


def rotas(compor: ComporPaginaDaSessao):
    # [livro:7]
    @app.get("/sessoes/{id}")
    async def sessao(req):
        return html(await compor.executar(req.params["id"]))
    # [/livro:7]

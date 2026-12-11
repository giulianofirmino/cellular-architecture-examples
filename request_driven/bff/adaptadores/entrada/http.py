"""Entrada HTTP do BFF do site: uma rota por tela, cada uma chamando o seu caso de uso."""
from __future__ import annotations

from comum.web import app, json

from ...aplicacao.consultas import Comprar, FilmesEmCartaz, MinhasCompras, RelatorioDoDia, TelaInicio


def rotas(minhas: MinhasCompras, relatorio: RelatorioDoDia, em_cartaz: FilmesEmCartaz, inicio: TelaInicio,
          comprar: Comprar):
    # [livro:24]
    @app.get("/minhas-compras")
    async def minhas_compras(req):
        return json(await minhas.executar(req.cliente_id))
    # [/livro:24]

    @app.get("/relatorios/compras")
    async def relatorio_do_dia(req):
        return json(await relatorio.executar(req.cinema_id, req.query["data"]))

    @app.get("/em-cartaz")
    async def filmes_em_cartaz(req):
        return json(await em_cartaz.executar(req.cinema_id))

    # [livro:46]
    @app.get("/inicio")
    async def tela_inicio(req):
        return json(await inicio.executar(req.cinema_id, req.usuario_id))
    # [/livro:46]

    @app.post("/compras")
    async def criar_compra(req):
        return json(await comprar.executar(req.json()), status=201)

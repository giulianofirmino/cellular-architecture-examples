"""API pública da Gestão de Filmes: o contrato com os outros serviços.

Expõe só o que os outros precisam; o esquema do MongoDB, que é da Gestão de Filmes, fica atrás
do repositório e pode mudar sem quebrar ninguém.
"""
from __future__ import annotations

from comum.web import app, json, resposta
from nosso_cinema.gestao_filmes.aplicacao import ConsultarFilme, ConsultarSessao


def rotas(consultar_filme: ConsultarFilme, consultar_sessao: ConsultarSessao):
    # [livro:2]
    @app.get("/filmes/{id}")
    async def filme(req):
        filme = await consultar_filme.executar(req.params["id"])          # caso de uso, não o banco
        if filme is None:
            return resposta(404)
        return json({"id": filme.id, "titulo": filme.titulo,
                     "classificacao": filme.classificacao})                # contrato

    @app.get("/sessoes/{id}")
    async def sessao(req):
        # [omitir]
        encontrada = await consultar_sessao.executar(req.params["id"])
        if encontrada is None or encontrada[0].cancelada:
            return resposta(404)
        s, f = encontrada
        return json({"id": s.id, "filmeId": f.id, "classificacao": f.classificacao, "sala": s.sala,
                     "inicio": s.inicio.isoformat(), "preco": s.preco.centavos, "ocupados": sorted(s.ocupados)})
        # [/omitir]
    # [/livro:2]

"""Monólito modular no laboratório: a mesma composição de `monolithic/principal.py`, com dados de exemplo.

O `principal.py` do livro cria os repositórios em memória dentro de `montar()`. Aqui a composição é a
mesma, mas os repositórios ficam acessíveis, para cadastrar um filme e uma sessão ao subir e
mostrar os IDs em GET /_dados. Assim dá para testar o fluxo da compra logo de cara:

    curl localhost:8000/_dados
    curl -X POST localhost:8000/compras -H 'Content-Type: application/json' \
         -d '{"clienteId": "cliente-1", "sessaoId": "<id da sessão>"}'
    curl -X POST localhost:8000/compras/<id da compra>/assentos -d '{"assentos": ["F7", "F8"]}'
    curl localhost:8000/compras/<id da compra>
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from comum.web import app, json
from monolithic.compra_ingressos.adaptadores.entrada.http import rotas
from monolithic.compra_ingressos.adaptadores.saida.gestao_filmes import GestaoFilmesLocal
from nosso_cinema.compra_ingressos.aplicacao import ConsultarCompra, CriarCompra, ReservarAssentos
from nosso_cinema.gestao_filmes.aplicacao import CadastrarFilme, ConsultarSessao, ProgramarSessao
from nosso_cinema.gestao_filmes.modelo import Sala
from nosso_cinema.memoria import (ComprasEmMemoria, EventosEmMemoria, FilmesEmMemoria, SalasEmMemoria,
                                  SessoesEmMemoria)

ASSENTOS = ("F7", "F8", "F9", "F10", "G7", "G8", "G9", "G10")


async def montar():
    filmes, sessoes, compras, eventos = FilmesEmMemoria(), SessoesEmMemoria(), ComprasEmMemoria(), EventosEmMemoria()
    salas = SalasEmMemoria(Sala("sala-1", len(ASSENTOS), ASSENTOS))

    # dados de exemplo: um filme e duas sessões, criados pelos próprios casos de uso
    filme = await CadastrarFilme(filmes, eventos).executar("Planeta Areia", "Uma jornada pelo deserto.", 155, "14")
    amanha = datetime.now(timezone.utc).replace(hour=20, minute=0, second=0, microsecond=0) + timedelta(days=1)
    programar = ProgramarSessao(filmes, salas, sessoes, eventos)
    sessoes_criadas = [await programar.executar(filme.id, "sala-1", amanha, 3000),
                       await programar.executar(filme.id, "sala-1", amanha + timedelta(hours=3), 3500)]

    # a composição do monolithic/principal.py
    acl = GestaoFilmesLocal(ConsultarSessao(sessoes, filmes))
    rotas(CriarCompra(compras, eventos, acl), ReservarAssentos(compras, eventos, acl), ConsultarCompra(compras))

    @app.get("/_dados")
    async def dados(req):
        """Só no laboratório: os IDs criados ao subir, para usar nos testes."""
        return json({
            "filme": {"id": filme.id, "titulo": filme.titulo, "classificacao": filme.classificacao},
            "sessoes": [{"id": s.id, "inicio": s.inicio.isoformat(), "preco": s.preco.centavos, "sala": "sala-1",
                         "assentos": list(ASSENTOS)} for s in sessoes_criadas],
            "eventosPublicados": [e.tipo for e, _ in eventos.publicados],
        })
    return app

"""Entrada gRPC da Gestão de Filmes: a programação, servida pelos casos de uso do núcleo."""
from __future__ import annotations

from nosso_cinema.gestao_filmes.aplicacao import ConsultarSessao, ConsultarSessoes
from request_driven.stubs import ListarSessoesReply, GestaoFilmesServicer, Sessao, grpc


class GestaoFilmesService(GestaoFilmesServicer):
    def __init__(self, consultar_sessoes: ConsultarSessoes, consultar_sessao: ConsultarSessao):
        self.consultar_sessoes, self.consultar_sessao = consultar_sessoes, consultar_sessao

    async def ListarSessoes(self, request, context):
        sessoes = await self.consultar_sessoes.executar(request.filme_id)
        if request.data:
            sessoes = [s for s in sessoes if s.inicio.date().isoformat() == request.data]
        return ListarSessoesReply(sessoes=[_sessao(s) for s in sessoes])

    async def Buscar(self, request, context):
        encontrada = await self.consultar_sessao.executar(request.id)
        if encontrada is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, "sessão não encontrada")
        return _sessao(encontrada[0])


def _sessao(s):
    return Sessao(id=s.id, filme_id=s.filme_id, sala=s.sala, inicio=s.inicio.isoformat(), preco=s.preco.centavos)

"""A mesma consulta, as sessões de um filme, em gRPC: servidor e cliente gerados do .proto."""
from __future__ import annotations

from request_driven.stubs import ListarSessoesReply, ListarSessoesRequest, GestaoFilmesServicer, GestaoFilmesStub, Sessao, canal, grpc


# [livro:rd_grpc_servidor]
class GestaoFilmesService(GestaoFilmesServicer):
    def __init__(self, gestao_filmes):
        self.gestao_filmes = gestao_filmes

    async def ListarSessoes(self, request, context):
        metadados = dict(context.invocation_metadata())
        sessoes = await self.gestao_filmes.listar(request.filme_id, request.data,
                                                correlacao=metadados.get("x-correlation-id"),
                                                prazo=context.time_remaining())   # o prazo veio na chamada
        return ListarSessoesReply(sessoes=[Sessao(id=s.id, sala=s.sala, inicio=s.inicio, preco=s.preco)
                                           for s in sessoes])


async def servir(gestao_filmes):
    servidor = grpc.aio.server()
    servidor.add_insecure_port("[::]:50051")
    from nosso_cinema_pb2_grpc import add_GestaoFilmesServicer_to_server
    add_GestaoFilmesServicer_to_server(GestaoFilmesService(gestao_filmes), servidor)
    await servidor.start(); await servidor.wait_for_termination()
# [/livro:rd_grpc_servidor]


# [livro:rd_grpc_cliente]
async def listar_sessoes(filme_id: str, data: str, correlacao: str, restante: float):
    async with canal("gestao_filmes") as ch:                     # uma conexão HTTP/2, reaproveitada
        resposta = await GestaoFilmesStub(ch).ListarSessoes(
            ListarSessoesRequest(filme_id=filme_id, data=data),   # tipos gerados: um campo errado não compila
            metadata=[("x-correlation-id", correlacao)],
            timeout=restante)                                  # vira o header grpc-timeout, e o servidor o enxerga
    return list(resposta.sessoes)
# [/livro:rd_grpc_cliente]

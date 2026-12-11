"""ACL da Compra de Ingressos para a Gestão de Filmes, por gRPC, com o prazo de quem chamou."""
from __future__ import annotations

import contextvars

from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.compra_ingressos.aplicacao import SessaoParaCompra
from request_driven.stubs import BuscarSessaoRequest, SessoesStub, canal, grpc

# prazo restante da requisição em andamento, definido pela entrada gRPC ou HTTP
prazo_restante: contextvars.ContextVar[float | None] = contextvars.ContextVar("prazo_restante", default=None)


class GestaoFilmesGrpc:
    def __init__(self):
        self.stub = SessoesStub(canal("sessoes"))

    async def sessao(self, sessao_id: str) -> SessaoParaCompra | None:
        try:
            s = await self.stub.Buscar(BuscarSessaoRequest(id=sessao_id),
                                       timeout=prazo_restante.get() or 0.5)   # o tempo que sobrou, não um novo
        except grpc.aio.AioRpcError as erro:
            if erro.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise                                        # inclusive DEADLINE_EXCEEDED: quem chamou já desistiu
        return SessaoParaCompra(s.id, Dinheiro(s.preco), frozenset(), "L")

"""Entrada gRPC da Compra de Ingressos: o mesmo caso de uso da API HTTP, exposto por gRPC."""
from __future__ import annotations

from nosso_cinema.comum.modelo import RegraDeNegocio
from nosso_cinema.compra_ingressos.aplicacao import CriarCompra, ReservarAssentos
from request_driven.stubs import CompraReply, ComprasServicer, grpc

from ..saida.gestao_filmes import prazo_restante


# [livro:47]
# Compra de Ingressos: usa o tempo que sobrou, não um novo timeout
class ComprasService(ComprasServicer):
    # [omitir]
    def __init__(self, criar: CriarCompra, reservar: ReservarAssentos):
        self.criar, self.reservar = criar, reservar

    # [/omitir]
    async def Criar(self, request, context):
        prazo_restante.set(context.time_remaining())        # segundos que sobraram do prazo do BFF
        try:
            compra = await self.criar.executar(request.cliente_id, request.sessao_id)   # a ACL usa o restante
            # [omitir]
            compra = await self.reservar.executar(compra.id, list(request.assentos))
            # [/omitir]
        except RegraDeNegocio as recusa:
            await context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(recusa))
        # se o prazo acabou, a chamada à Gestão de Filmes falha com StatusCode.DEADLINE_EXCEEDED
        return CompraReply(id=compra.id, situacao=compra.situacao.value, valor=compra.valor.centavos)
# [/livro:47]

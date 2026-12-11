"""Saída da Compra de Ingressos para a Emissão de Ingressos (porta Comandos, passo "ingressos").

A chamada é síncrona: a resposta da Emissão é o resultado do passo, que este adaptador devolve
à orquestração. A chave de idempotência nasce uma vez por intenção e se repete nas tentativas.
"""
from __future__ import annotations

from comum.resiliencia import com_retry
from request_driven.stubs import EmissaoStub, EmitirIngressosRequest, canal, grpc


class EmissaoGrpc:
    def __init__(self, ao_responder):
        self.stub = EmissaoStub(canal("emissao"))
        self.ao_responder = ao_responder                 # entrega o resultado à orquestração

    # [livro:38]
    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None:
        compra_id = dados["compraId"]
        metadata = [("idempotency-key", f"emitir-ingressos-{compra_id}"), ("x-correlation-id", correlacao)]
        pedido = EmitirIngressosRequest(compra_id=compra_id, sessao_id=dados["sessaoId"], assentos=dados["assentos"])
        # [livro:39]
        # [so:39]
        # a chave de idempotência é a mesma em todas as tentativas
        # [/so:39]
        try:
            resposta = await com_retry(lambda: self.stub.EmitirIngressos(pedido, metadata=metadata, timeout=2.0))
        except grpc.aio.AioRpcError as erro:
            if erro.code() != grpc.StatusCode.FAILED_PRECONDITION:       # falha técnica: sobe
                raise
            # [omitir: recusa de negócio: vira EmissaoRecusada para a orquestração]
            return await self.ao_responder("EmissaoRecusada", "error", {"compraId": compra_id,
                                           "code": "ASSENTOS_INDISPONIVEIS", "message": erro.details()}, correlacao)
            # [/omitir]
        # [/livro:39]
        await self.ao_responder("IngressosEmitidos", "event",
                                {"compraId": compra_id, "ingressos": list(resposta.ingressos)}, correlacao)
    # [/livro:38]

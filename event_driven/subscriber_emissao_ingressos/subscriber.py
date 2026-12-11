"""Event Subscriber da Emissão de Ingressos: processo separado, só adaptador.

Lê o canal, traduz cada evento no comando que o endpoint espera e faz a chamada. A Emissão
de Ingressos não conhece o Kafka; ela só expõe o endpoint gRPC `EmitirIngressos`.
"""
from __future__ import annotations

from comum.kafka import consumidor
from request_driven.stubs import EmissaoStub, EmitirIngressosRequest, grpc


# [livro:115]
# subscriber-pagamentos: ponte entre o canal carrinho-compras.outbound e o endpoint da Emissão de Ingressos
async def executar():
    emissao = EmissaoStub(grpc.aio.insecure_channel("emissao-ingressos:50051"))
    async for msg in consumidor("carrinho-compras.outbound", grupo="subscriber-emissao-ingressos"):
        evento = msg.value
        if evento["type"] != "PagamentoAprovado":
            continue
        await emissao.EmitirIngressos(EmitirIngressosRequest(compra_id=evento["data"]["compraId"]),   # o comando
                                      metadata=[("x-correlation-id", evento["correlationid"])])
# [/livro:115]

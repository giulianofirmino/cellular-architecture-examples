"""Event Error Re-Executor da Emissão de Ingressos: aplicação técnica, só adaptadores e a política.

Lê o Dead Letter Stream da própria Emissão de Ingressos e aplica a política de retentativa: a
depender do erro, chama de novo o serviço pela API, depois de um intervalo crescente; os demais
esperam uma decisão da equipe. Nunca republica no canal de origem, que é de outro contexto.
"""
from __future__ import annotations

import asyncio

from comum.kafka import consumidor
from request_driven.stubs import EmissaoStub, EmitirIngressosRequest, grpc

MAX_TENTATIVAS = 5


# [livro:85]
async def executar(pendentes):
    emissao = EmissaoStub(grpc.aio.insecure_channel("emissao-ingressos:50051"))
    async for msg in consumidor("emissao-ingressos.outbound.dls", grupo="re-executor-emissao"):
        falha = msg.value
        detalhes, original = falha["data"]["failureDetails"], falha["data"]["originalEvent"]
        tentativas, resolvida = detalhes["attempts"], False
        while detalhes["retryable"] and tentativas < MAX_TENTATIVAS:
            await asyncio.sleep(2 ** tentativas)               # backoff exponencial: 2 s, 4 s, 8 s...
            tentativas += 1
            try:                                               # chama o serviço de novo, pela API
                await emissao.EmitirIngressos(
                    EmitirIngressosRequest(compra_id=original["data"]["compraId"]),
                    metadata=[("x-correlation-id", original["correlationid"]),
                              ("idempotency-key", original["id"])])   # o id do evento: não emite em dobro
                resolvida = True
                break
            except grpc.aio.AioRpcError as erro:
                if erro.code() not in (grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED):
                    break                                      # não é temporário: não adianta repetir
        if not resolvida:
            await pendentes.registrar(falha, tentativas)       # aguarda correção e decisão da equipe
# [/livro:85]

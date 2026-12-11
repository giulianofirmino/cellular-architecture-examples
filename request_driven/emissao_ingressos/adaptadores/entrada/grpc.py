"""Entrada gRPC da Emissão de Ingressos, com a cadeia idempotente (Idempotent Chain of Responsibility).

O primeiro elo é técnico e fica no adaptador; o segundo é o caso de uso do núcleo, que não sabe
que repetições existem.
"""
from __future__ import annotations

from datetime import datetime, timezone

from nosso_cinema.emissao_ingressos.aplicacao import EmitirIngressos
from request_driven.stubs import EmissaoServicer, EmitirIngressosReply, grpc


# [livro:37]
# elo 1: idempotência pela chave enviada por quem chama
def idempotente(processados, proximo):
    async def elo(request, context):
        chave = dict(context.invocation_metadata()).get("idempotency-key")
        if not chave:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "idempotency-key obrigatória")
        anterior = await processados.buscar(chave)
        if anterior:
            return anterior.resposta              # repetição: mesma resposta, sem tocar no domínio
        resposta = await proximo(request, context)
        await processados.salvar(chave=chave, resposta=resposta, em=datetime.now(timezone.utc))
        return resposta
    return elo


# elo 2: o caso de uso — não sabe que repetições existem
def emitir(caso_de_uso: EmitirIngressos):
    async def elo(request, context):
        ingressos = await caso_de_uso.executar(request.compra_id, request.sessao_id, list(request.assentos),
                                               correlacao=dict(context.invocation_metadata()).get("x-correlation-id"))
        if not ingressos:                         # EmissaoRecusada: recusa de negócio, não se repete
            await context.abort(grpc.StatusCode.FAILED_PRECONDITION, "ASSENTOS_INDISPONIVEIS")
        return EmitirIngressosReply(ingressos=ingressos)
    return elo


class EmissaoService(EmissaoServicer):
    def __init__(self, processados, caso_de_uso: EmitirIngressos):
        self.EmitirIngressos = idempotente(processados, emitir(caso_de_uso))
# [/livro:37]

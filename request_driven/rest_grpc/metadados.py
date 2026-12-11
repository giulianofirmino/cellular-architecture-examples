"""Metadados gRPC no servidor: um interceptor lê o que vem na chamada e devolve o que vai no trailer."""
from __future__ import annotations

from contextvars import ContextVar

from request_driven.stubs import grpc

chamada: ContextVar[dict] = ContextVar("chamada", default={})

import types

_Interceptor = grpc.aio.ServerInterceptor if isinstance(grpc, types.ModuleType) else object   # sem grpcio: object


# [livro:rd_grpc_interceptor]
class Metadados(_Interceptor):                         # grpc.aio.ServerInterceptor
    """Lê os metadados de toda chamada, antes do serviço, como um middleware HTTP lê os headers."""
    OBRIGATORIOS = ("authorization", "x-source", "x-correlation-id")

    async def intercept_service(self, continuation, details):
        meta = dict(details.invocation_metadata)          # chaves em minúsculas; -bin para valores binários
        faltando = [k for k in self.OBRIGATORIOS if k not in meta]
        handler = await continuation(details)
        if faltando:
            async def recusar(request, context):
                await context.abort(grpc.StatusCode.UNAUTHENTICATED, f"metadados ausentes: {faltando}")
            return grpc.unary_unary_rpc_method_handler(recusar)
        chamada.set({k: meta.get(k) for k in (*self.OBRIGATORIOS, "idempotency-key")})
        return handler
# [/livro:rd_grpc_interceptor]


# [livro:rd_grpc_trailer]
async def responder(context, resposta, versao_contrato: str):
    # o que o servidor devolve além da mensagem vai nos metadados iniciais ou finais (trailer)
    context.set_trailing_metadata((("x-correlation-id", chamada.get()["x-correlation-id"]),
                                   ("x-contract-version", versao_contrato)))
    return resposta
# [/livro:rd_grpc_trailer]

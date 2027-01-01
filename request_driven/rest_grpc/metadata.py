from __future__ import annotations

from contextvars import ContextVar

from request_driven.stubs import grpc

call: ContextVar[dict] = ContextVar("call", default={})

import types

_Interceptor = grpc.aio.ServerInterceptor if isinstance(grpc, types.ModuleType) else object


# [book:rd_grpc_interceptor]
class Metadata(_Interceptor):
    REQUIRED = ("authorization", "x-source", "x-correlation-id")

    async def intercept_service(self, continuation, details):
        meta = dict(details.invocation_metadata)
        missing = [k for k in self.REQUIRED if k not in meta]
        handler = await continuation(details)
        if missing:
            async def reject(request, context):
                await context.abort(grpc.StatusCode.UNAUTHENTICATED, f"missing metadata: {missing}")
            return grpc.unary_unary_rpc_method_handler(reject)
        call.set({k: meta.get(k) for k in (*self.REQUIRED, "idempotency-key")})
        return handler
# [/book:rd_grpc_interceptor]


# [book:rd_grpc_trailer]
async def answer(context, response, contract_version: str):
    context.set_trailing_metadata((("x-correlation-id", call.get()["x-correlation-id"]),
                                   ("x-contract-version", contract_version)))
    return response
# [/book:rd_grpc_trailer]

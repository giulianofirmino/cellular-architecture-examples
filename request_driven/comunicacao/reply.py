"""Request-Reply: a resposta da chamada volta por uma fila de saída (outbound), dentro da mesma chamada."""
from __future__ import annotations

import asyncio
from uuid import uuid4

from comum.canais import consumir, publicar
from comum.web import Requisicao, app, json

RESPOSTAS = "compra-ingressos.outbound.checkout-7"               # a fila de volta (outbound) desta réplica do BFF
esperando: dict[str, asyncio.Future] = {}                 # correlação -> a chamada que espera


# [livro:rcp_reply]
@app.post("/v1/compras/{id}/confirmacao")                 # no BFF: a tela espera a confirmação
async def confirmar(req: Requisicao):
    correlacao = str(uuid4())
    esperando[correlacao] = asyncio.get_running_loop().create_future()
    await publicar("compra-ingressos.inbound", {"kind": "command", "type": "ConfirmarCompra", "correlationid": correlacao,
                                       "replyto": RESPOSTAS, "data": {"compraId": req.params["id"]}})
    try:                                                  # a chamada HTTP continua aberta, esperando o canal
        resposta = await asyncio.wait_for(esperando[correlacao], timeout=3.0)
        return json(resposta["data"], status=409 if resposta["kind"] == "error" else 200)
    except asyncio.TimeoutError:                          # sem resposta no prazo: a compra segue, a tela não espera
        return json({"situacao": "PROCESSANDO", "correlationId": correlacao}, status=202)
    finally:
        esperando.pop(correlacao, None)


@consumir(RESPOSTAS)                                      # a fila de volta entrega à chamada que espera
async def ao_responder(msg):
    if (futuro := esperando.get(msg["correlationid"])) and not futuro.done():
        futuro.set_result(msg)
# [/livro:rcp_reply]

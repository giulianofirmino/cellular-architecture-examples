"""Entrada HTTP do Carrinho de Compras: pagamentos, registro de webhooks e o retorno do gateway."""
from __future__ import annotations

import os
from secrets import token_hex

from comum.web import app, json, resposta
from nosso_cinema.carrinho_compras.aplicacao import AprovarPagamento, RegistrarResultado, RespostaDoGateway

URL = os.environ.get("URL", "https://carrinho-compras.nossocinema.internal")


def rotas(aprovar: AprovarPagamento, registrar_resultado: RegistrarResultado, webhooks):
    @app.post("/pagamentos")
    async def pagar(req):
        pedido = req.json()
        pagamento = await aprovar.executar(pedido["compraId"], pedido["valor"],
                                           chave=req.headers["Idempotency-Key"],
                                           correlacao=req.headers.get("X-Correlation-Id"),
                                           callback_do_gateway=f"{URL}/webhooks/gateway",
                                           callback=pedido.get("callbackUrl"))
        return json({"id": pagamento.id, "situacao": pagamento.situacao.value}, status=202)   # PIX: minutos

    @app.post("/webhooks/gateway")
    async def resultado_do_gateway(req):
        r = req.json()
        await registrar_resultado.executar(r["pagamentoId"],
                                           RespostaDoGateway(r["status"] == "AUTORIZADO", r.get("autorizacao")))
        return resposta(200)

    # [livro:22]
    # registro de interessados
    @app.post("/webhooks")
    async def registrar_webhook(req):
        corpo = req.json()
        registro = await webhooks.registrar(evento=corpo["evento"], url=corpo["url"], segredo=token_hex(32))
        return json(registro, status=201)            # o segredo é usado para assinar as notificações
    # [/livro:22]

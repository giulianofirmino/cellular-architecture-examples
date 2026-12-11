"""Entradas do Checkout (BFF): a rota da tela e o webhook das respostas.

Em Command-Driven, o BFF só tem canal de saída, `checkout-ingressos.outbound`. As respostas aos comandos que ele
envia chegam pelo webhook `/callbacks/respostas`, informado no `replyto` de cada comando.
"""
from __future__ import annotations

from comum.web import app, json, resposta

from ...aplicacao.espera_limitada import ReservarComEspera


def rotas(reservar: ReservarComEspera):
    # [livro:129]
    @app.post("/compras/{id}/assentos")
    async def reservar_assentos(req):
        status, corpo = await reservar.executar(req.params["id"], req.json())
        return json(corpo, status=status)

    @app.post("/callbacks/respostas")                     # o webhook: o replyto dos comandos do BFF
    async def ao_responder(req):
        await reservar.ao_receber(req.json())
        return resposta(204)
    # [/livro:129]

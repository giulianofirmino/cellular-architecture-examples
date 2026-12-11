"""Entrada HTTP da Compra de Ingressos: a API do BFF e os retornos do Carrinho de Compras.

Os handlers só traduzem HTTP para os casos de uso: autenticam o retorno, descartam repetições
e entregam o resultado à orquestração (ConduzirCompra), que decide o próximo passo.
"""
from __future__ import annotations

import hmac
import os
import time

from comum.web import app, http, json, json_loads, resposta
from nosso_cinema.comum.modelo import RegraDeNegocio
from nosso_cinema.compra_ingressos.aplicacao import ConduzirCompra, CriarCompra, ReservarAssentos

from ..saida.gestao_filmes import prazo_restante

SEGREDO_PAGAMENTO = os.environ.get("SEGREDO_PAGAMENTO", "definido-no-cofre-de-segredos").encode()
SESSOES = os.environ.get("SESSOES", "http://gestao-filmes.nossocinema.internal")


def rotas(criar: CriarCompra, reservar: ReservarAssentos, conduzir: ConduzirCompra, callbacks, configuracao):
    # [livro:44]
    # Compra de Ingressos: decide sozinha, com dados que são dela
    @app.post("/compras")
    async def criar_compra(req):
        corpo = req.json()
        try:
            compra = await criar.executar(corpo["clienteId"], corpo["sessaoId"], idade=corpo.get("idade"),
                                          correlacao=req.headers.get("X-Correlation-Id"))
            compra = await reservar.executar(compra.id, corpo["assentos"])        # reserva os assentos
        except RegraDeNegocio as recusa:
            return json({"code": recusa.codigo, "message": str(recusa)}, status=422)
        return json({"id": compra.id, "situacao": compra.situacao.value, "total": compra.valor.centavos},
                    status=201)
    # [/livro:44]

    # [livro:50]
    @app.post("/callbacks/pagamento")
    async def callback_pagamento(req):
        assinatura = hmac.new(SEGREDO_PAGAMENTO, req.body, "sha256").hexdigest()
        if not hmac.compare_digest(assinatura, req.headers.get("X-Signature", "")):
            return resposta(401)                                     # autenticação da chamada de retorno
        corpo = json_loads(req.body)
        if await callbacks.ja_processado(corpo["pagamentoId"]):
            return resposta(200)                                     # idempotência
        aprovado = corpo["situacao"] == "APROVADO"
        await conduzir.executar("PagamentoAprovado" if aprovado else "PagamentoRecusado",
                                "event" if aprovado else "error", corpo,
                                correlacao=req.headers["X-Correlation-Id"], mensagem_id=corpo["pagamentoId"])
        await callbacks.registrar(corpo["pagamentoId"])
        return resposta(200)               # sem 200, o Carrinho de Compras repete o callback mais tarde
    # [/livro:50]

    # [livro:23]
    # recebimento: confere a assinatura antes de alterar o estado
    @app.post("/webhooks/pagamento")
    async def webhook_pagamento(req):
        segredo = await configuracao.ler("segredoPagamento")
        esperado = hmac.new(segredo.encode(), req.body, "sha256").hexdigest()
        if not hmac.compare_digest(esperado, req.headers.get("X-Signature", "")):
            return resposta(401)
        mensagem = json_loads(req.body)                              # CloudEvents
        await conduzir.executar(mensagem["type"], mensagem["kind"], mensagem["data"],
                                correlacao=mensagem["correlationid"], mensagem_id=mensagem["id"])
        return resposta(200)
    # [/livro:23]

    # [livro:48]
    @app.get("/compras/{id}/sessao")
    async def sessao_da_compra(req):
        deadline = float(req.headers["X-Request-Deadline"])          # instante limite, em segundos (epoch)
        restante = deadline - time.time()
        if restante <= 0:
            return resposta(504)                                       # quem chamou já desistiu
        sessao = await http.get(f"{SESSOES}/sessoes/{req.params['id']}",
                                headers={"X-Request-Deadline": str(deadline)},   # repassa o mesmo prazo
                                timeout=restante)                                # e não espera mais que o restante
        return json(sessao.json())
    # [/livro:48]

    return prazo_restante

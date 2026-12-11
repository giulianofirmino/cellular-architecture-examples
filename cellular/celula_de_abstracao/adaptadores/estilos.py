"""Abstraction Cell (Carrinho de Compras, sobre o gateway de pagamento): os adaptadores de cada estilo.

O núcleo é o do Carrinho de Compras: AprovarPagamento e RegistrarResultado, com o modelo
Pagamento. O gateway externo fica atrás da porta GatewayDePagamento; o resultado sai pela porta
Eventos, que cada estilo implementa à sua maneira.
"""
from __future__ import annotations

import os

from comum.caixas import Caixas, Remetentes, RespostasAoRemetente
from comum.canais import consumir, publicar
from comum.eventos import EventosNoCanal, EventosNoKafka
from comum.kafka import producer
from comum.sinais import EventosComoSinais
from comum.web import app, http, json, resposta
from nosso_cinema.carrinho_compras.aplicacao import AprovarPagamento, RegistrarResultado, RespostaDoGateway
from nosso_cinema.memoria import EventosEmMemoria

URL = os.environ.get("URL", "https://carrinho-compras.nossocinema.internal")
SOURCE = "carrinho-compras-cell"


def webhook_do_gateway(registrar: RegistrarResultado):
    """Comum aos estilos assíncronos: o gateway responde aqui, e o caso de uso publica o resultado."""
    @app.post("/webhooks/gateway")
    async def resultado_do_gateway(req):
        r = req.json()
        await registrar.executar(r["pagamentoId"], RespostaDoGateway(r["status"] == "AUTORIZADO", r.get("autorizacao")))
        return resposta(200)


class EventosPorCallback:
    """Porta Eventos em Request-Driven assíncrono: o resultado vai para a URL de quem pediu."""

    def __init__(self, pagamentos):
        self.pagamentos = pagamentos

    async def publicar(self, evento, correlacao=None):
        p = await self.pagamentos.por_id(evento.pagamento_id)
        await http.post(p.callback, json={"pagamentoId": p.id, "status": p.situacao.value})   # responde a quem pediu


def request_driven(pagamentos, gateway, processados):
    # [livro:212]
    aprovar = AprovarPagamento(pagamentos, gateway, EventosEmMemoria(), processados)

    @app.post("/pagamentos")
    async def aprovar_agora(req):
        pedido = req.json()
        pagamento = await aprovar.executar(pedido["compraId"], pedido["valor"], chave=req.headers["Idempotency-Key"])
        return json({"id": pagamento.id, "situacao": pagamento.situacao.value})      # espera o gateway
    # [/livro:212]


def request_driven_assincrono(pagamentos, gateway, processados):
    # [livro:213]
    eventos = EventosPorCallback(pagamentos)
    aprovar = AprovarPagamento(pagamentos, gateway, eventos, processados)
    webhook_do_gateway(RegistrarResultado(pagamentos, eventos))

    @app.post("/pagamentos")
    async def pedir_pagamento(req):
        pedido = req.json()
        pagamento = await aprovar.executar(pedido["compraId"], pedido["valor"], chave=req.headers["Idempotency-Key"],
                                           callback_do_gateway=f"{URL}/webhooks/gateway", callback=pedido["callbackUrl"])
        return json({"id": pagamento.id}, status=202)
    # [/livro:213]


def event_driven(pagamentos, gateway, processados):
    # [livro:214]
    eventos = EventosNoKafka(producer, "carrinho-compras.outbound", SOURCE)   # aprovado (event) ou recusado (error)
    webhook_do_gateway(RegistrarResultado(pagamentos, eventos))
    # [/livro:214]
    return AprovarPagamento(pagamentos, gateway, eventos, processados)


def _consumir_comandos(aprovar: AprovarPagamento, remetentes: Remetentes | None = None):
    @consumir("carrinho-compras.inbound")
    async def ao_receber(cmd):
        if remetentes:
            remetentes.guardar(cmd)
        if cmd["type"] == "AprovarPagamento":
            await aprovar.executar(cmd["data"]["compraId"], cmd["data"]["valor"], chave=cmd["id"],
                                   correlacao=cmd["correlationid"], callback_do_gateway=f"{URL}/webhooks/gateway")


def command_driven(pagamentos, gateway, processados, canal):
    # [livro:215]
    remetentes = Remetentes()
    resultados = RespostasAoRemetente(Caixas(canal), remetentes, SOURCE)
    _consumir_comandos(AprovarPagamento(pagamentos, gateway, resultados, processados), remetentes)   # pedido
    webhook_do_gateway(RegistrarResultado(pagamentos, resultados))       # evento: a quem pediu, pelo replyto
    # [/livro:215]


def message_driven(pagamentos, gateway, processados):
    # [livro:216]
    eventos = EventosNoCanal(publicar, "carrinho-compras.outbound", SOURCE)
    _consumir_comandos(AprovarPagamento(pagamentos, gateway, eventos, processados))   # pedido por comando
    webhook_do_gateway(RegistrarResultado(pagamentos, eventos))                       # como em Event-Driven
    # [/livro:216]


def signal_driven(pagamentos, gateway, processados, signals):
    # [livro:217]
    eventos = EventosComoSinais(signals)                                # PagamentoAprovado ou PagamentoRecusado
    aprovar = AprovarPagamento(pagamentos, gateway, eventos, processados)
    signals.on("AprovarPagamento", lambda c: aprovar.executar(c.get("compraId"), c.get("valor"), chave=c.id,
                                                               correlacao=c.correlationid,
                                                               callback_do_gateway=f"{URL}/webhooks/gateway"))
    webhook_do_gateway(RegistrarResultado(pagamentos, eventos))
    # [/livro:217]

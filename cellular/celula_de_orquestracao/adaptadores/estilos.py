"""Orchestration Cell (Compra SAGA): os adaptadores de cada estilo.

O núcleo é o ConduzirCompra e o ProcessoDeCompra da Compra de Ingressos: o modelo diz o próximo
passo e a compensação. Cada estilo muda como os comandos saem (porta Comandos) e como os
resultados chegam (a entrada que chama ConduzirCompra).
"""
from __future__ import annotations

import os

from comum.caixas import Caixas, ComandosNasCaixas
from comum.canais import consumir, publicar
from comum.sinais import ComandosComoSinais
from comum.web import app, http, resposta
from nosso_cinema.compra_ingressos.aplicacao import ConduzirCompra

URL = os.environ.get("URL", "https://compra-saga.nossocinema.internal")
ENDPOINTS = {"pagamentos": os.environ.get("CARRINHO", "http://carrinho-compras") + "/pagamentos",
             "ingressos": os.environ.get("EMISSAO", "http://emissao-ingressos") + "/ingressos",
             "compras": os.environ.get("COMPRAS", "http://compra-ingressos") + "/compras"}
SOURCE = "compra-saga-cell"


class ComandosPorChamada:
    """Request-Driven síncrono: cada passo é uma chamada, e a resposta é o resultado do passo."""

    def __init__(self):
        self.conduzir: ConduzirCompra | None = None

    # [livro:218]
    async def enviar(self, destino, tipo, dados, correlacao=None):
        r = await http.post(ENDPOINTS[destino], json={"comando": tipo, **dados})
        resultado = r.json()                             # ex.: {"type": "PagamentoAprovado", "kind": "event", ...}
        await self.conduzir.executar(resultado["type"], resultado["kind"], dados, correlacao)   # próximo passo
    # [/livro:218]


class ComandosComCallback:
    """Request-Driven assíncrono e Event-Driven: chama a etapa e não espera o resultado."""

    def __init__(self, callback: str | None):
        self.callback = callback

    # [livro:219]
    async def enviar(self, destino, tipo, dados, correlacao=None):
        await http.post(ENDPOINTS[destino], json={"comando": tipo, **dados,
                                                  **({"callbackUrl": self.callback} if self.callback else {})},
                        headers={"X-Correlation-Id": correlacao})
    # [/livro:219]


def request_driven_assincrono(conduzir: ConduzirCompra):
    # [livro:219]
    @app.post("/webhooks/etapas")
    async def etapa_concluida(req):
        r = req.json()                                   # cada célula responde pelo webhook da orquestração
        await conduzir.executar(r["type"], r["kind"], r["data"], req.headers["X-Correlation-Id"], r["id"])
        return resposta(200)
    # [/livro:219]


def event_driven(conduzir: ConduzirCompra):
    # [livro:220]
    # a orquestração chama as células (ComandosComCallback sem callback) e avança com os eventos delas
    for canal in ("compra-ingressos.outbound", "carrinho-compras.outbound", "emissao-ingressos.outbound"):
        consumir(canal, lambda e: conduzir.executar(e["type"], e["kind"], e["data"], e["correlationid"], e["id"]))
    # [/livro:220]


def command_driven(conduzir_com, canal):
    # [livro:221]
    conduzir = conduzir_com(ComandosNasCaixas(Caixas(canal), SOURCE, "compra-saga.inbound"))   # com o replyto

    @consumir("compra-saga.inbound")                    # os eventos voltam só para a caixa de entrada
    async def ao_receber(r):
        await conduzir.executar(r["type"], r["kind"], r["data"], r["correlationid"], r["id"])
    # [/livro:221]


class ComandosNoCanalDeSaida:
    """Message-Driven: o comando sai pelo canal de saída, e os Routers o levam à célula certa."""

    # [livro:222]
    async def enviar(self, destino, tipo, dados, correlacao=None):
        await publicar("compra-saga.outbound", {"kind": "command", "type": tipo, "data": dados,
                                               "correlationid": correlacao, "destino": destino})
    # [/livro:222]


def message_driven(conduzir_com):
    # [livro:222]
    conduzir = conduzir_com(ComandosNoCanalDeSaida())

    @consumir("compra-saga.inbound")
    async def ao_receber(e):
        await conduzir.executar(e["type"], e["kind"], e["data"], e["correlationid"], e["id"])
    # [/livro:222]


def signal_driven(conduzir_com, signals):
    # [livro:223]
    conduzir = conduzir_com(ComandosComoSinais(signals))            # AprovarPagamento, EmitirIngressos...
    for sinal, tipo in {"AssentosReservados": "AssentosReservados", "PagamentoAprovado": "PagamentoAprovado",
                        "PagamentoRecusado": "PagamentoRecusado", "IngressosEmitidos": "IngressosEmitidos",
                        "EmissaoRecusada": "EmissaoRecusada"}.items():
        signals.on(sinal, lambda e, tipo=tipo: conduzir.executar(tipo, e.kind, e.data, e.correlationid, e.id))
    # [/livro:223]

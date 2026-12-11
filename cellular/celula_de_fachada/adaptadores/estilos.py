"""Facade Cell (API de Parceiros): os adaptadores de cada estilo."""
from __future__ import annotations

import os
from uuid import uuid4

from comum.caixas import comando
from comum.canais import consumir, publicar
from comum.web import app, http, json, resposta

from ..aplicacao.api_parceiros import CriarCompraParceiro, Projetar

COMPRAS = os.environ.get("COMPRAS", "http://compra-ingressos")
SOURCE = "api-parceiros-cell"
WEBHOOK = os.environ.get("API_PARCEIROS", "https://api-parceiros.nossocinema.internal") + "/callbacks/respostas"


def rotas(criar: CriarCompraParceiro, status: int):
    # [livro:243]
    # [livro:244]
    # [livro:245]
    # [livro:246]
    # [livro:247]
    @app.post("/v1/compras")                             # o contrato com os parceiros não muda entre os estilos
    async def criar_compra(req):
        return json(await criar.executar(req.json()), status=status)    # 201 síncrono; 202 nos demais
    # [/livro:247]
    # [/livro:246]
    # [/livro:245]
    # [/livro:244]
    # [/livro:243]


class PedidosPorHttp:
    # [livro:243]
    # [livro:244]
    async def criar_compra(self, pedido):
        return (await http.post(f"{COMPRAS}/compras", json=pedido)).json()
    # [/livro:244]
    # [/livro:243]


class PedidosPorComando:
    # [livro:245]
    async def criar_compra(self, pedido):
        cmd = comando("CriarCompra", pedido, str(uuid4()), SOURCE, WEBHOOK)   # o replyto: o webhook da API
        await publicar("parceiros.outbound", cmd)            # o roteador entrega à Compra de Ingressos
        return {"id": cmd["correlationid"]}
    # [/livro:245]


class PedidosNoCanalDeSaida:
    # [livro:246]
    async def criar_compra(self, pedido):
        cmd = comando("ReservarAssentos", pedido, str(uuid4()), SOURCE)
        await publicar("parceiros.outbound", cmd)        # o pedido vira um comando no canal de saída
        return {"id": pedido["compraId"]}
    # [/livro:246]


class PedidosComoSinais:
    def __init__(self, signals):
        self.signals = signals

    # [livro:247]
    async def criar_compra(self, pedido):
        await self.signals.emit(Signal.command("ReservarAssentos", correlationid=str(uuid4()), data=pedido))
        return {"id": pedido["compraId"]}
    # [/livro:247]


class AvisosNoCanal:
    def __init__(self, como_comando: bool):
        self.como_comando = como_comando

    # [livro:244]
    # [livro:245]
    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        dados = {"compraId": compra_id, "situacao": situacao}
        mensagem = (comando("Notificar", dados, correlacao, SOURCE) if self.como_comando
                    else {"kind": "event", "type": "CompraAtualizada", "data": dados, "correlationid": correlacao})
        await publicar("notificacoes-parceiros.inbound", mensagem)
    # [/livro:245]
    # [/livro:244]


def projection(projetar: Projetar):
    # [livro:244]
    @consumir("parceiros.inbound")                       # eventos levados por um padrão até o .inbound
    async def projetar_evento(e):
        await projetar.executar(e["data"]["compraId"], e["type"], e["correlationid"])
    # [/livro:244]


def projection_no_webhook(atualizar: Projetar):
    # [livro:245]
    @app.post("/callbacks/respostas")                    # a Projection: as respostas dos comandos da API
    async def ao_responder(req):
        r = req.json()
        await atualizar.executar(r["data"]["compraId"], r["type"], r["correlationid"])
        return resposta(204)
    # [/livro:245]


from signals import Signal  # noqa: E402

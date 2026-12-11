"""Presentation Cell (Checkout): os adaptadores de cada estilo, sobre os mesmos casos de uso."""
from __future__ import annotations

import os
from uuid import uuid4

from comum.caixas import comando
from comum.canais import consumir, publicar
from comum.web import app, http, json, resposta

from ..aplicacao.checkout import Comprar, ConsultarCompra, Projetar

COMPRAS = os.environ.get("COMPRAS", "http://compra-ingressos")
NOTIFICACOES_UI = os.environ.get("NOTIFICACOES_UI", "http://notificacoes-ui")
SOURCE = "checkout-cell"
WEBHOOK = os.environ.get("CHECKOUT", "https://checkout.nossocinema.internal") + "/callbacks/respostas"


def rotas(comprar: Comprar, consultar: ConsultarCompra, status_da_compra: int = 202):
    """Comum a todos os estilos: a API da tela chama os casos de uso."""
    @app.post("/checkout")
    async def criar_compra(req):
        return json(await comprar.executar(req.json()), status=status_da_compra)

    @app.get("/checkout/{id}")
    async def consultar_compra(req):
        return json(await consultar.executar(req.params["id"]))


# Request-Driven ----------------------------------------------------------------------------------
class DominioPorHttp:
    """Pedidos e Leitura em Request-Driven: o BFF repassa tudo, de forma síncrona, à Compra."""

    # [livro:224]
    async def criar_compra(self, pedido):
        return (await http.post(f"{COMPRAS}/compras", json=pedido)).json()

    async def compra(self, compra_id):
        return (await http.get(f"{COMPRAS}/compras/{compra_id}")).json()
    # [/livro:224]


class AvisosPorHttp:
    """Avisos em Request-Driven: o Notifier chama a Notification Cell."""

    # [livro:225]
    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        await http.post(f"{NOTIFICACOES_UI}/notificacoes", json={"compraId": compra_id, "situacao": situacao})
    # [/livro:225]


def notifier(projetar: Projetar):
    # [livro:225]
    # Notifier: o retorno assíncrono da Compra chega por webhook
    @app.post("/webhooks/compras")
    async def retorno_da_compra(req):
        r = req.json()
        await projetar.executar(r["compraId"], r["situacao"])
        return resposta(200)
    # [/livro:225]


# Event-Driven ------------------------------------------------------------------------------------
class AvisosNoCanalDaNotificacao:
    # [livro:226]
    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        await publicar("notificacoes-ui.inbound", {"kind": "event", "type": "CompraAtualizada",
                                                   "data": {"compraId": compra_id, "situacao": situacao},
                                                   "correlationid": correlacao})
    # [/livro:226]


def projection_no_canal(projetar: Projetar, canal: str = "checkout-ingressos.inbound"):
    # [livro:226]
    @consumir(canal)                   # eventos levados por um padrão até o .inbound
    async def projetar_evento(e):
        await projetar.executar(e["data"]["compraId"], e["type"], e["correlationid"])
    # [/livro:226]


# Command-Driven ----------------------------------------------------------------------------------
class PedidosPorComando:
    # [livro:227]
    async def criar_compra(self, pedido):
        cmd = comando("CriarCompra", pedido, str(uuid4()), SOURCE, WEBHOOK)   # o replyto: o webhook do BFF
        await publicar("checkout-ingressos.outbound", cmd)                    # o roteador entrega à Compra de Ingressos
        return {"correlationid": cmd["correlationid"]}
    # [/livro:227]


class AvisosPorComando:
    # [livro:227]
    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        await publicar("checkout-ingressos.outbound", comando("Notificar", {"compraId": compra_id, "situacao": situacao},
                                                    correlacao, SOURCE))   # o roteador leva à notificação
    # [/livro:227]


def projection_no_webhook(atualizar: Projetar):
    # [livro:227]
    @app.post("/callbacks/respostas")  # a Projection tem o webhook: o BFF só tem canal de saída
    async def ao_responder(req):       # resultado ou erro: atualiza o modelo de leitura e avisa a tela
        r = req.json()
        await atualizar.executar(r["data"]["compraId"], r["type"], r["correlationid"])
        return resposta(204)
    # [/livro:227]


# Message-Driven ----------------------------------------------------------------------------------
class SaidaUnica:
    """Pedidos e Avisos em Message-Driven: tudo sai pelo canal de saída do BFF; os Routers distribuem."""

    # [livro:228]
    async def criar_compra(self, pedido):
        await publicar("checkout-ingressos.outbound", comando("ReservarAssentos", pedido, str(uuid4()), SOURCE))
        return {}

    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        await publicar("checkout-ingressos.outbound", {"kind": "event", "type": "CompraAtualizada",
                                             "data": {"compraId": compra_id, "situacao": situacao},
                                             "correlationid": correlacao})
    # [/livro:228]


# Signal-Driven -----------------------------------------------------------------------------------
class Sinais:
    def __init__(self, signals):
        self.signals = signals

    # [livro:229]
    async def criar_compra(self, pedido):
        await self.signals.emit(Signal.command("ReservarAssentos", correlationid=str(uuid4()), data=pedido))
        return {}

    async def compra_atualizada(self, compra_id, situacao, correlacao=None):
        await self.signals.emit(Signal.event("CompraAtualizada", correlationid=correlacao,
                                             data={"compraId": compra_id, "situacao": situacao}))
    # [/livro:229]


def projection_de_sinais(projetar: Projetar, signals):
    # [livro:229]
    for tipo in ("AssentosReservados", "CompraConfirmada", "CompraCancelada"):
        signals.on(tipo, lambda e, tipo=tipo: projetar.executar(e.get("compraId"), tipo, e.correlationid))
    # [/livro:229]


from signals import Signal  # noqa: E402

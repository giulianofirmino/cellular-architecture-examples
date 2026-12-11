"""Processing Cell (Compra de Ingressos): os adaptadores de cada estilo.

O núcleo da célula é o mesmo em todos: o caso de uso ReservarAssentos e o modelo Compra, em
nosso_cinema/compra_ingressos. Cada estilo muda só por onde o comando entra e por onde o
resultado sai, ou seja, quais adaptadores implementam as portas.
"""
from __future__ import annotations

from comum.caixas import Caixas, Remetentes, RespostasAoRemetente
from comum.canais import consumir, publicar
from comum.eventos import EventosNoCanal, EventosNoKafka
from comum.kafka import producer
from comum.sinais import EventosComoSinais
from comum.web import app, em_segundo_plano, http, json, resposta
from nosso_cinema.compra_ingressos.aplicacao import CancelarComprasSessao, ReservarAssentos
from nosso_cinema.memoria import EventosEmMemoria

SOURCE = "compra-ingressos-cell"


def request_driven(compras, filmes):
    reservar = ReservarAssentos(compras, EventosEmMemoria(), filmes)   # sem canais: o resultado é a resposta

    # [livro:206]
    @app.post("/compras/{id}/assentos")
    async def reservar_assentos(req):
        compra = await reservar.executar(req.params["id"], req.json()["assentos"])
        return json({"id": compra.id, "situacao": compra.situacao.value, "valor": compra.valor.centavos})
    # [/livro:206]

    # [livro:207]
    @app.post("/compras/{id}/assentos/pedidos")
    async def pedir_reserva(req):
        pedido = req.json()
        async def reservar_e_avisar():
            compra = await reservar.executar(req.params["id"], pedido["assentos"])
            await http.post(pedido["callbackUrl"], json={"compraId": compra.id, "situacao": compra.situacao.value})
        em_segundo_plano(reservar_e_avisar())            # responde já; o resultado vai pelo callback
        return resposta(202)
    # [/livro:207]


def event_driven(compras, filmes):
    # [livro:208]
    eventos = EventosNoKafka(producer, "compra-ingressos.outbound", SOURCE)     # o resultado vira um evento
    reservar = ReservarAssentos(compras, eventos, filmes)
    cancelar_da_sessao = CancelarComprasSessao(compras, eventos)

    @app.post("/compras/{id}/assentos")
    async def reservar_assentos(req):
        await reservar.executar(req.params["id"], req.json()["assentos"])
        return resposta(202)

    @consumir("gestao-filmes.outbound")
    async def ao_receber(e):
        if e["type"] == "SessaoCancelada":
            await cancelar_da_sessao.executar(e["data"]["sessaoId"], e["correlationid"])
    # [/livro:208]


def command_driven(compras, filmes, canal):
    # [livro:209]
    remetentes = Remetentes()
    resultados = RespostasAoRemetente(Caixas(canal), remetentes, SOURCE)   # evento ou erro, a quem pediu
    reservar = ReservarAssentos(compras, resultados, filmes)

    @consumir("compra-ingressos.inbound")
    async def ao_receber(cmd):
        remetentes.guardar(cmd)
        if cmd["type"] == "ReservarAssentos":           # a recusa vira ReservaRecusada (kind: error)
            await reservar.executar(cmd["data"]["compraId"], cmd["data"]["assentos"], correlacao=cmd["correlationid"])
    # [/livro:209]


def message_driven(compras, filmes):
    # [livro:210]
    reservar = ReservarAssentos(compras, EventosNoCanal(publicar, "compra-ingressos.outbound", SOURCE), filmes)

    @consumir("compra-ingressos.inbound")
    async def ao_receber(cmd):
        if cmd["type"] == "ReservarAssentos":
            await reservar.executar(cmd["data"]["compraId"], cmd["data"]["assentos"], correlacao=cmd["correlationid"])
    # [/livro:210]


def signal_driven(compras, filmes, signals):
    # [livro:211]
    reservar = ReservarAssentos(compras, EventosComoSinais(signals), filmes)   # emite AssentosReservados
    signals.on("ReservarAssentos",
               lambda cmd: reservar.executar(cmd.get("compraId"), cmd.get("assentos"), correlacao=cmd.correlationid))
    # [/livro:211]

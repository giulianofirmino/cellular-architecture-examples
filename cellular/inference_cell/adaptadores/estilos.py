"""Inference Cell (Detecção de Fraudes): os adaptadores de cada estilo."""
from __future__ import annotations

from dataclasses import dataclass

from comum.caixas import Caixas, Remetentes, RespostasAoRemetente
from comum.canais import consumir, publicar
from comum.web import app, em_segundo_plano, http, json, resposta
from nosso_cinema.comum.modelo import EventoDeDominio
from signals import Signal

from ..aplicacao.risco import AvaliarRisco

SOURCE = "deteccao-fraudes"


@dataclass(frozen=True)
class RiscoCalculado(EventoDeDominio):
    compra_id: str
    score: float


def request_driven(avaliar: AvaliarRisco):
    # [livro:254]
    @app.post("/risco")
    async def risco(req):
        return json({"score": await avaliar.executar(req.json()["cpf"])})     # na própria resposta
    # [/livro:254]

    # [livro:255]
    @app.post("/risco/avaliacoes")
    async def avaliacao(req):
        pedido = req.json()
        async def avaliar_e_avisar():
            score = await avaliar.executar(pedido["cpf"])
            await http.post(pedido["callbackUrl"], json={"compraId": pedido["compraId"], "score": score})
        em_segundo_plano(avaliar_e_avisar())             # o resultado volta por webhook
        return resposta(202)
    # [/livro:255]


def event_driven(avaliar: AvaliarRisco):
    # [livro:256]
    @consumir("compra-ingressos.outbound")
    async def ao_receber(e):
        if e["type"] != "CompraCriada":
            return
        score = await avaliar.executar(e["data"]["cpf"])
        await publicar("risco.outbound", {"kind": "event", "type": "RiscoCalculado", "correlationid": e["correlationid"],
                                          "data": {"compraId": e["data"]["compraId"], "score": score}})
    # [/livro:256]


def command_driven(avaliar: AvaliarRisco, canal):
    # [livro:257]
    remetentes = Remetentes()
    resultados = RespostasAoRemetente(Caixas(canal), remetentes, SOURCE)   # a predição vai a quem pediu

    @consumir("risco.inbound")
    async def ao_receber(cmd):
        remetentes.guardar(cmd)
        score = await avaliar.executar(cmd["data"]["cpf"])
        await resultados.publicar(RiscoCalculado(cmd["data"]["compraId"], score), cmd["correlationid"])
    # [/livro:257]


def message_driven(avaliar: AvaliarRisco):
    # [livro:258]
    @consumir("risco.inbound")
    async def ao_receber(cmd):
        score = await avaliar.executar(cmd["data"]["cpf"])
        await publicar("risco.outbound", {"kind": "event", "type": "RiscoCalculado", "correlationid": cmd["correlationid"],
                                          "data": {"compraId": cmd["data"]["compraId"], "score": score}})
    # [/livro:258]


def signal_driven(avaliar: AvaliarRisco, signals):
    # [livro:259]
    async def avaliar_compra(e):
        if AvaliarRisco.suspeito(await avaliar.executar(e.get("cpf"))):
            await signals.emit(Signal.alert("FraudeDetectada", correlationid=e.correlationid,
                                            data={"cpf": e.get("cpf"), "nivel": "ALTO"}))   # um alerta para todos
    signals.on("CompraCriada", avaliar_compra)
    # [/livro:259]

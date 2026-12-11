"""Generative Cell em Signal-Driven: o agente conversa, consulta, pergunta, age e se adapta por sinais."""
from __future__ import annotations

from typing import Protocol

from signals import Signal

from ..aplicacao.atendimento import Atender


class Contexto(Protocol):
    async def adicionar(self, conversa: str, trechos: list) -> None: ...
    async def de(self, conversa: str) -> dict: ...


class Politicas(Protocol):
    async def ajustar(self, conversa: str, score: float) -> None: ...
    async def restringir(self, cpf: str) -> None: ...


def receber(signals, atender: Atender, contexto: Contexto, politicas: Politicas):
    # [livro:253]
    # mensagem do usuário, encaminhada pelo BFF do site
    async def ao_receber_mensagem(m):
        conversa = m.correlationid
        await signals.emit(Signal.question("PerguntaConhecimento", correlationid=conversa,   # Knowledge Cell
                                           data={"pergunta": m.get("texto")}))
        await signals.emit(Signal.question("PerguntaRecomendacaoFilmes", correlationid=conversa,   # outro agente
                                           data={"clienteId": m.get("clienteId")}))

    async def ao_receber_recomendacao(r):
        trechos = (await contexto.de(r.correlationid)).get("trechos")   # o que a Knowledge Cell devolveu
        texto = await atender.executar(r.get("clienteId"), str(r.get("sugestoes")), r.correlationid, trechos)
        await signals.emit(Signal.answer("RespostaAtendimentoCliente", correlationid=r.correlationid,   # volta ao BFF
                                         data={"texto": texto}))

    signals.on("PerguntaAtendimentoCliente", ao_receber_mensagem)
    signals.on("RespostaConhecimento", lambda r: contexto.adicionar(r.correlationid, r.get("trechos")))
    signals.on("RespostaRecomendacaoFilmes", ao_receber_recomendacao)
    # resposta da Inference Cell, consultada antes de oferecer um reembolso
    signals.on("RespostaDeteccaoFraudes", lambda r: politicas.ajustar(r.correlationid, r.get("score")))
    # alertas mudam o comportamento do agente
    signals.on("FraudeDetectada", lambda a: politicas.restringir(a.get("cpf")))
    # [/livro:253]


class FerramentasComoSinais:
    """Ação no domínio em Signal-Driven: a ferramenta emite o comando."""

    def __init__(self, signals):
        self.signals = signals

    async def reservar_assentos(self, compra_id, assentos, correlacao=None):
        await self.signals.emit(Signal.command("ReservarAssentos", correlationid=correlacao,
                                               data={"compraId": compra_id, "assentos": assentos}))

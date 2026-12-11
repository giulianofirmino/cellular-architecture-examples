"""A Saída e a entrada do agente em cada arquitetura. O agente e o ConsumidorDoAgente não mudam."""
from __future__ import annotations

import asyncio
from uuid import uuid4

from comum.caixas import comando
from comum.canais import consumir, publicar
from comum.web import app, em_segundo_plano, http, resposta

from .base import ConsumidorDoAgente


def _resposta(conversa: str, texto: str) -> dict:
    return {"kind": "answer", "type": "RespostaAtendimentoCliente", "correlationid": conversa, "data": {"texto": texto}}

def _prazo(correlacao: str) -> dict:
    return {"id": str(uuid4()), "kind": "event", "type": "PrazoEsgotado", "correlationid": correlacao, "data": {}}


# [livro:ad_event_driven]
class SaidaEventDriven:
    """Ações são chamadas a endpoints; o resultado assíncrono chega como evento no tópico do executor."""
    def __init__(self, endpoints: dict[str, str]):
        self.endpoints = endpoints                         # ação → URL do executor

    async def acao(self, nome, entrada, correlacao):
        await http.post(self.endpoints[nome], json=entrada, headers={"correlationid": correlacao,
                                                                     "Idempotency-Key": correlacao})

    async def resposta(self, conversa, texto):
        await publicar("atendimento.outbound", _resposta(conversa, texto), chave=conversa)

    async def prazo(self, correlacao, segundos):          # sem caixa própria: um agendador chama o agente
        await http.post("http://agendador/lembretes", json={"em": segundos, "url": "http://atendimento/prazos",
                                                            "mensagem": _prazo(correlacao)})

def entrada_event_driven(consumidor: ConsumidorDoAgente, topicos: list[str]):
    @app.post("/conversas/perguntas")                      # a pergunta chega por uma chamada, aceita na hora
    async def perguntar(req):
        p = req.json()
        em_segundo_plano(consumidor.receber({"id": p["id"], "kind": "question", "type": "PerguntaAtendimentoCliente",
                                             "correlationid": p["conversaId"], "data": {"texto": p["texto"]}}))
        return resposta(202)

    @app.post("/prazos")                                   # o agendador devolve o prazo esgotado
    async def prazo(req):
        await consumidor.receber(req.json())
        return resposta(204)

    for t in topicos:                                      # os tópicos de saída de quem executa as ações
        consumir(t, consumidor.receber)
# [/livro:ad_event_driven]


# [livro:ad_command_driven]
class SaidaCommandDriven:
    """Ações são comandos na caixa de quem executa; os eventos voltam à caixa de entrada do agente."""
    def __init__(self, caixas, resultados, destinos: dict[str, str]):
        self.caixas, self.resultados, self.destinos = caixas, resultados, destinos

    async def acao(self, nome, entrada, correlacao):
        await self.caixas.enviar(f"{self.destinos[nome]}.inbound", comando(nome, entrada, correlacao, "atendimento",
                                                                           "atendimento.inbound"))

    async def resposta(self, conversa, texto):
        from command_driven.agente_atendimento.agente import RespostaAtendimentoCliente
        await self.resultados.publicar(RespostaAtendimentoCliente(conversa, texto), conversa)   # kind answer

    async def prazo(self, correlacao, segundos):           # a própria caixa, com atraso
        await self.caixas.enviar("atendimento.inbound", _prazo(correlacao), atraso=segundos)

def entrada_command_driven(consumidor: ConsumidorDoAgente):
    consumir("atendimento.inbound", consumidor.receber)    # perguntas, eventos, erros e prazos
# [/livro:ad_command_driven]


# [livro:ad_message_driven]
class SaidaMessageDriven:
    """Ações e respostas saem pelo canal de saída do agente, sem destino."""
    async def acao(self, nome, entrada, correlacao):
        await publicar("atendimento.outbound", {"kind": "command", "type": nome, "correlationid": correlacao,
                                                "data": entrada})

    async def resposta(self, conversa, texto):
        await publicar("atendimento.outbound", _resposta(conversa, texto))

    async def prazo(self, correlacao, segundos):
        await publicar("atendimento.inbound", _prazo(correlacao), atraso=segundos)

def entrada_message_driven(consumidor: ConsumidorDoAgente):
    consumir("atendimento.inbound", consumidor.receber)
# [/livro:ad_message_driven]


# [livro:ad_signal_driven]
class SaidaSignalDriven:
    """Ações e respostas são sinais; o prazo é um temporizador da própria célula."""
    def __init__(self, signals, Signal):
        self.signals, self.Signal, self.ao_esgotar = signals, Signal, None

    async def acao(self, nome, entrada, correlacao):
        await self.signals.emit(self.Signal.command(nome, correlationid=correlacao, data=entrada))

    async def resposta(self, conversa, texto):
        await self.signals.emit(self.Signal.answer("RespostaAtendimentoCliente", correlationid=conversa,
                                                   data={"texto": texto}))

    async def prazo(self, correlacao, segundos):
        async def esperar():                               # se a réplica cair, a pausa continua no checkpointer
            await asyncio.sleep(segundos)
            await self.ao_esgotar(_prazo(correlacao))
        asyncio.create_task(esperar())

def entrada_signal_driven(consumidor: ConsumidorDoAgente, saida: SaidaSignalDriven, signals):
    """Interesse na pergunta e em tudo o que as ações produzem, convertido para o mesmo formato de mensagem."""
    saida.ao_esgotar = consumidor.receber
    async def receber(s):
        await consumidor.receber({"id": s.id, "kind": s.kind, "type": s.type,
                                  "correlationid": s.correlationid, "data": s.data})
    signals.on("PerguntaAtendimentoCliente", receber)
    for produzido in {p for a in signals.actions for p in a["produces"]}:
        signals.on(produzido, receber)
# [/livro:ad_signal_driven]

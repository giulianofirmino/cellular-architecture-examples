"""Workflow Event-Based nos Workflows do LlamaIndex: cada passo consome um evento e emite outro."""
from __future__ import annotations

from typing import Literal
from agentic.modelos import MODELO_RAPIDO, sem_provedor

try:
    from llama_index.llms.anthropic import Anthropic
    from workflows import Workflow, step
    from workflows.events import Event, StartEvent, StopEvent
except ImportError:                                          # para os módulos carregarem sem o framework
    from pydantic import BaseModel as Event
    from agentic._ausente import Anthropic
    StartEvent = StopEvent = Event
    Workflow = object

    def step(f):
        return f


# [livro:ag_eventos]
class Classificado(Event):
    mensagem: str
    assunto: Literal["troca", "dúvida", "reclamação"]


class Respondido(Event):
    resposta: str


class Atendimento(Workflow):
    llm = Anthropic(model=sem_provedor(MODELO_RAPIDO))

    @step
    async def classificar(self, ev: StartEvent) -> Classificado:          # roda quando o fluxo começa
        assunto = await self.llm.acomplete(f"Responda só troca, dúvida ou reclamação: {ev.mensagem}")
        return Classificado(mensagem=ev.mensagem, assunto=str(assunto).strip())

    @step
    async def responder(self, ev: Classificado) -> Respondido | StopEvent:  # roda quando chega Classificado
        if ev.assunto == "reclamação":
            return StopEvent(result={"encaminhar": ev.mensagem})              # o evento escolhe o caminho
        r = await self.llm.acomplete(f"Responda ao cliente do Nosso Cinema sobre {ev.assunto}: {ev.mensagem}")
        return Respondido(resposta=str(r))

    @step
    async def finalizar(self, ev: Respondido) -> StopEvent:
        return StopEvent(result={"resposta": ev.resposta})


async def atender(mensagem: str) -> dict:
    return await Atendimento(timeout=60).run(mensagem=mensagem)      # os argumentos viram o StartEvent
# [/livro:ag_eventos]

"""As ferramentas dos agentes: as ações recebidas da plataforma e as perguntas declaradas pelo agente.

Chamar uma ferramenta é emitir um sinal (o comando da ação ou a pergunta) e esperar o que volta,
ligado à chamada pelo correlationId.
"""
from __future__ import annotations

import asyncio
from uuid import uuid4

from signals import Signal, SignalClient


# [livro:sd_ferramentas]
class Ferramentas:
    """As ações recebidas da plataforma e as perguntas declaradas, no formato de ferramentas do modelo."""
    def __init__(self, signals: SignalClient, perguntas: list[Signal] = ()):
        self.signals, self.pendentes = signals, {}
        self.perguntas = {p.type: p for p in perguntas}

    def definicoes(self) -> list[dict]:                 # o formato que o modelo espera, a cada chamada
        produzidos = {p for a in self.signals.actions for p in a["produces"]}
        for tipo in produzidos | {resposta(t) for t in self.perguntas}:
            self.signals.on(tipo, self.concluir)        # o evento, o resultado, o erro ou a resposta encerra a chamada
        acoes = [{"name": a["name"], "description": a["description"], "input_schema": a["input_schema"]}
                 for a in self.signals.actions]
        return acoes + [{"name": p.type, "description": p.descricao, "input_schema": p.schemas[p.atual]}
                        for p in self.perguntas.values()]

    async def chamar(self, nome: str, entrada: dict, conversa: str, prazo: float = 30) -> dict:
        correlacao = f"{conversa}:{uuid4().hex[:8]}"   # a conversa e, dentro dela, a chamada
        futuro = asyncio.get_running_loop().create_future()
        self.pendentes[correlacao] = futuro
        criar = Signal.question if nome in self.perguntas else Signal.command
        await self.signals.emit(criar(nome, correlationid=correlacao, data=entrada))
        try:
            s = await asyncio.wait_for(futuro, prazo)
        except asyncio.TimeoutError:                     # sem retorno no prazo: o modelo decide o que fazer
            return {"tipo": "SemRetorno", "detalhe": f"{nome} não respondeu em {prazo:.0f}s"}
        finally:
            self.pendentes.pop(correlacao, None)
        return {"tipo": s.type, "natureza": s.kind, **s.data}   # o que o modelo lê como retorno

    async def concluir(self, s: Signal) -> None:
        if (futuro := self.pendentes.get(s.correlationid)) and not futuro.done():
            futuro.set_result(s)

def resposta(pergunta: str) -> str:                     # PerguntaRecomendacaoFilmes → RespostaRecomendacaoFilmes
    return "Resposta" + pergunta.removeprefix("Pergunta")
# [/livro:sd_ferramentas]

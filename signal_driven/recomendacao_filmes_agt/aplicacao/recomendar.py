"""Caso de uso do agente de recomendação (IA): responder à pergunta com o mesmo correlationid."""
from __future__ import annotations

import json

from signal_driven.agentes.ferramentas import Ferramentas
from signal_driven.agentes.llm import conversar
from signals import Signal, SignalClient


# [livro:sd_recomendar]
SISTEMA = ("Você recomenda filmes em cartaz. Consulte a programação antes de recomendar, sugira apenas "
           "sessões que existem e explique a escolha em poucas frases.")

class Recomendar:
    def __init__(self, signals: SignalClient, ferramentas: Ferramentas):
        self.signals, self.ferramentas = signals, ferramentas

    async def executar(self, pergunta: Signal) -> None:
        mensagens = [{"role": "user", "content": json.dumps(pergunta.data, ensure_ascii=False)}]
        # as ferramentas são as ações de Programação, como ConsultarProgramacaoDia
        texto = await conversar(SISTEMA, mensagens, self.ferramentas, pergunta.correlationid)
        await self.signals.emit(Signal.answer("RespostaRecomendacaoFilmes", correlationid=pergunta.correlationid,
                                              data={"resposta": texto}))
# [/livro:sd_recomendar]

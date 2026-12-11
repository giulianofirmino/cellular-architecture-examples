"""Adaptadores do agente de recomendação (IA): responde perguntas e consulta a programação pelas ações."""
from __future__ import annotations

from signals import Cell, SignalClient

from ..aplicacao.recomendar import Recomendar


# [livro:sd_qa_recomendacao]
# agente de recomendação (IA): responde perguntas e consulta a programação pelas ações
async def conectar() -> SignalClient:
    return await SignalClient.connect(
        Cell.named("recomendacao-filmes")
            .in_group("Atendimento")
            .emits("RespostaRecomendacaoFilmes")
            .interested_in("PerguntaRecomendacaoFilmes")
            .interested_in("*", context_group="Programacao", kind="command"))   # as ações da programação

def receber(signals: SignalClient, recomendar: Recomendar) -> None:
    signals.on("PerguntaRecomendacaoFilmes", recomendar.executar)
    signals.start()
# [/livro:sd_qa_recomendacao]

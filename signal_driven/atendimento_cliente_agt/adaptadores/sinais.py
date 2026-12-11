"""Adaptadores do agente de atendimento (IA): a declaração, as ferramentas e os receptores.

Com outros agentes, o agente só troca perguntas e respostas; para que algo aconteça, emite os
comandos das ações que a plataforma lhe informa.
"""
from __future__ import annotations

from signal_driven.agentes.ferramentas import Ferramentas
from signals import Cell, Signal, SignalClient

from ..aplicacao.atender import Politicas

# [livro:sd_qa_atendimento]
# agente de atendimento (IA): com outros agentes, só perguntas e respostas
PERGUNTA_RECOMENDACAO = Signal(
    "PerguntaRecomendacaoFilmes",
    "Pergunta a um especialista em filmes o que recomendar, em linguagem natural, com o contexto ao lado.",
    schemas={"V1": {"type": "object", "required": ["pergunta"],
                    "properties": {"pergunta": {"type": "string"}, "contexto": {"type": "object"}}}})

ATENDIMENTO = (Cell.named("atendimento-cliente")
                   .in_group("Atendimento")
                   .emits(PERGUNTA_RECOMENDACAO)
                   .interested_in("RespostaRecomendacaoFilmes"))

def ferramentas(signals: SignalClient) -> Ferramentas:
    # perguntar ao especialista é uma ferramenta do modelo, como as ações
    return Ferramentas(signals, perguntas=[PERGUNTA_RECOMENDACAO])
# [/livro:sd_qa_atendimento]


# [livro:sd_acoes_atendimento]
async def conectar() -> SignalClient:
    return await SignalClient.connect(
        ATENDIMENTO
            .interested_in("*", context_group="Vendas", kind="command")   # o que é possível fazer em Vendas
            .interested_in("*", context_group="Vendas", kind="alert"))    # e tudo o que Vendas alerta

def receber(signals: SignalClient, politicas: Politicas) -> None:
    # [sem:sd_acoes_atendimento]
    # [livro:sd_alerta_atendimento]
    # agente de atendimento (IA): não oferece reembolsos nem trocas a esse CPF
    signals.on("FraudeDetectada", lambda sinal: politicas.restringir(sinal.get("cpf")))
    # [/livro:sd_alerta_atendimento]
    # [/sem]
    # os demais alertas de Vendas ajustam o comportamento do agente
    signals.on("*", lambda alerta: politicas.ajustar(alerta.type, alerta.data), kind="alert")
    signals.start()
# [/livro:sd_acoes_atendimento]

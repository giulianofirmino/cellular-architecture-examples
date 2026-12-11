"""Conversa entre agentes no AutoGen: dois agentes trocam mensagens até chegarem a uma grade viável."""
from __future__ import annotations

from agentic.modelos import MODELO_RACIOCINIO, sem_provedor

try:
    from autogen_agentchat.agents import AssistantAgent
    from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_ext.models.anthropic import AnthropicChatCompletionClient
except ImportError:
    from agentic._ausente import (AnthropicChatCompletionClient, AssistantAgent, MaxMessageTermination,
                                  RoundRobinGroupChat, TextMentionTermination)


# [livro:ag_conversa_agentes]
modelo = AnthropicChatCompletionClient(model=sem_provedor(MODELO_RACIOCINIO))

programador = AssistantAgent("programador", model_client=modelo, system_message=(
    "Você propõe a programação da semana do Nosso Cinema: filmes, salas e horários. "
    "Ajuste a proposta a cada restrição que a operação apontar."))

operacao = AssistantAgent("operacao", model_client=modelo, system_message=(
    "Você conhece as salas, a limpeza entre sessões e as equipes do Nosso Cinema. "
    "Aponte cada restrição que a proposta violar. Quando não houver nenhuma, responda APROVADA."))

# os dois falam em turnos, até a operação aprovar ou até o limite de rodadas
equipe = RoundRobinGroupChat([programador, operacao],
                             termination_condition=TextMentionTermination("APROVADA") | MaxMessageTermination(12))


async def montar_grade(semana: str) -> str:
    resultado = await equipe.run(task=f"Monte a programação da semana de {semana}.")
    return resultado.messages[-2].content           # a última proposta, antes da aprovação
# [/livro:ag_conversa_agentes]

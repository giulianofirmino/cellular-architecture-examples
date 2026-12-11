"""Multiagente com transferência (handoff) em LangGraph: o agente ativo passa a conversa adiante."""
from __future__ import annotations

from typing import NotRequired

try:
    from langchain.agents import AgentState, create_agent
    from langchain.messages import ToolMessage
    from langchain.tools import ToolRuntime, tool
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import START, StateGraph
    from langgraph.types import Command
except ImportError:
    from agentic._ausente import (START, AgentState, Command, InMemorySaver, StateGraph, ToolMessage, ToolRuntime,
                                  create_agent, tool)
    AgentState = dict

from agentic.single.conversa import buscar_filmes
from agentic.single.tarefas import assentos_livres, consultar_compra, trocar_sessao
from agentic.modelos import MODELO_RACIOCINIO


# [livro:ag_handoff]
class Conversa(AgentState):
    agente_ativo: NotRequired[str]                            # quem está com a conversa


def transferir_para(destino: str, descricao: str):
    @tool(f"transferir_para_{destino}", description=descricao)
    def transferir(runtime: ToolRuntime) -> Command:
        aviso = ToolMessage(content=f"Conversa transferida para {destino}.", tool_call_id=runtime.tool_call_id)
        return Command(goto=destino, graph=Command.PARENT,    # sai do agente atual e vai ao destino
                       update={"agente_ativo": destino,
                               "messages": [runtime.state["messages"][-1], aviso]})   # o contexto vai junto
    return transferir


atendimento = create_agent(
    model=MODELO_RACIOCINIO, state_schema=Conversa,
    tools=[buscar_filmes, transferir_para("vendas", "Quando o cliente quiser comprar ou trocar ingressos.")],
    system_prompt="Você tira dúvidas sobre filmes e sessões do Nosso Cinema.")
vendas = create_agent(
    model=MODELO_RACIOCINIO, state_schema=Conversa,
    tools=[consultar_compra, assentos_livres, trocar_sessao,
           transferir_para("atendimento", "Quando o assunto não for compra nem troca.")],
    system_prompt="Você resolve compras e trocas de sessão, sempre confirmando com o cliente.")

grafo = StateGraph(Conversa)
grafo.add_node("atendimento", atendimento)
grafo.add_node("vendas", vendas)
grafo.add_conditional_edges(START, lambda c: c.get("agente_ativo", "atendimento"),   # a conversa volta a
                            ["atendimento", "vendas"])                               # quem estava com ela
conversa = grafo.compile(checkpointer=InMemorySaver())
# [/livro:ag_handoff]

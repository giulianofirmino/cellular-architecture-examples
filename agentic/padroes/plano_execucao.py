"""Padrão planejar e executar: o plano inteiro primeiro, depois cada passo, revendo o plano quando um falha."""
from __future__ import annotations

from typing import TypedDict

from pydantic import BaseModel
from agentic.modelos import MODELO_PLANEJAMENTO, MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._ausente import END, START, StateGraph, create_agent, init_chat_model


# [livro:ag_plano_execucao]
class Plano(BaseModel):
    passos: list[str]


class Estado(TypedDict):
    objetivo: str
    plano: list[str]
    feitos: list[str]


planejador = init_chat_model(MODELO_PLANEJAMENTO).with_structured_output(Plano)
executor = create_agent(MODELO_RACIOCINIO, tools=[])   # as ferramentas da programação


async def planejar(estado: Estado) -> dict:
    p = await planejador.ainvoke(f"Planeje, em passos curtos, como atingir: {estado['objetivo']}. "
                                 f"Já feito: {estado['feitos']}")
    return {"plano": p.passos}


async def executar(estado: Estado) -> dict:
    passo, *resto = estado["plano"]                       # executa um passo de cada vez
    r = await executor.ainvoke({"messages": [{"role": "user", "content": passo}]})
    return {"plano": resto, "feitos": estado["feitos"] + [f"{passo}: {r['messages'][-1].content}"]}


def seguir(estado: Estado) -> str:
    return "executar" if estado["plano"] else END


grafo = StateGraph(Estado)
grafo.add_node("planejar", planejar); grafo.add_node("executar", executar)
grafo.add_edge(START, "planejar"); grafo.add_edge("planejar", "executar")
grafo.add_conditional_edges("executar", seguir)
programacao_da_semana = grafo.compile()
# [/livro:ag_plano_execucao]

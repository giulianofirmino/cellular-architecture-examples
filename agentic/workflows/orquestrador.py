"""Workflow orquestrador e executores em LangGraph: a newsletter de estreias, uma seção por filme."""
from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Send
except ImportError:
    from agentic._ausente import END, START, Send, StateGraph, init_chat_model


# [livro:ag_orquestrador]
class Plano(BaseModel):
    filmes: list[str]                                   # as subtarefas, decididas em tempo de execução


class Estado(TypedDict):
    estreias: str
    filmes: list[str]
    secoes: Annotated[list[str], operator.add]          # os executores escrevem aqui em paralelo
    newsletter: str


def montar_newsletter(llm=None):
    llm = llm or init_chat_model(MODELO_RACIOCINIO)

    def orquestrar(estado: Estado) -> dict:
        plano = llm.with_structured_output(Plano).invoke(
            f"Quais filmes destas estreias merecem uma seção na newsletter?\n{estado['estreias']}")
        return {"filmes": plano.filmes}

    def distribuir(estado: Estado) -> list[Send]:
        return [Send("escrever", {"filme": f}) for f in estado["filmes"]]   # um executor por filme

    def escrever(tarefa: dict) -> dict:
        return {"secoes": [llm.invoke(f"Escreva um parágrafo convidativo sobre {tarefa['filme']}.").content]}

    def sintetizar(estado: Estado) -> dict:
        return {"newsletter": "\n\n".join(estado["secoes"])}

    grafo = StateGraph(Estado)
    grafo.add_node("orquestrar", orquestrar)
    grafo.add_node("escrever", escrever)
    grafo.add_node("sintetizar", sintetizar)
    grafo.add_edge(START, "orquestrar")
    grafo.add_conditional_edges("orquestrar", distribuir, ["escrever"])
    grafo.add_edge("escrever", "sintetizar")
    grafo.add_edge("sintetizar", END)
    return grafo.compile()
# [/livro:ag_orquestrador]

"""Workflow avaliador e otimizador em LangGraph: a sinopse é reescrita até o guia de estilo aprová-la."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._ausente import END, START, StateGraph, init_chat_model

GUIA = "até 300 caracteres, sem spoilers, em segunda pessoa, sem adjetivos superlativos"


# [livro:ag_avaliador]
class Avaliacao(BaseModel):
    aprovada: bool
    critica: str


class Estado(TypedDict):
    filme: str
    sinopse: str
    critica: str
    tentativas: int
    aprovada: bool


def montar_revisao(llm=None, maximo: int = 3):
    llm = llm or init_chat_model(MODELO_RACIOCINIO)

    def gerar(estado: Estado) -> dict:
        pedido = f"Escreva a sinopse de {estado['filme']} seguindo: {GUIA}."
        if estado.get("critica"):
            pedido += f"\nCorrija: {estado['critica']}"
        return {"sinopse": llm.invoke(pedido).content, "tentativas": estado.get("tentativas", 0) + 1}

    def avaliar(estado: Estado) -> dict:
        a = llm.with_structured_output(Avaliacao).invoke(
            f"A sinopse segue o guia ({GUIA})?\n{estado['sinopse']}")
        return {"aprovada": a.aprovada, "critica": a.critica}

    def decidir(estado: Estado) -> Literal["gerar", "__end__"]:
        if estado["aprovada"] or estado["tentativas"] >= maximo:   # sem limite, o ciclo pode não convergir
            return END
        return "gerar"

    grafo = StateGraph(Estado)
    grafo.add_node("gerar", gerar)
    grafo.add_node("avaliar", avaliar)
    grafo.add_edge(START, "gerar")
    grafo.add_edge("gerar", "avaliar")
    grafo.add_conditional_edges("avaliar", decidir, ["gerar", END])
    return grafo.compile()
# [/livro:ag_avaliador]

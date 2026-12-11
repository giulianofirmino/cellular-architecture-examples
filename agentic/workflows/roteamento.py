"""Workflow de roteamento em LangGraph: cada mensagem do atendimento segue para o fluxo especializado."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field
from agentic.modelos import MODELO_RAPIDO

try:
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._ausente import END, START, StateGraph, init_chat_model


# [livro:ag_roteamento]
class Estado(TypedDict):
    mensagem: str
    assunto: str
    resposta: str


class Rota(BaseModel):
    assunto: Literal["troca", "duvida", "reclamacao"] = Field(description="o assunto da mensagem do cliente")


def montar_roteamento(llm=None):
    llm = llm or init_chat_model(MODELO_RAPIDO)     # classificar pede um modelo pequeno
    classificador = llm.with_structured_output(Rota)              # a saída é um schema, e não texto livre

    def classificar(estado: Estado) -> dict:
        return {"assunto": classificador.invoke(estado["mensagem"]).assunto}

    def especialista(instrucoes: str):
        def responder(estado: Estado) -> dict:
            return {"resposta": llm.invoke([("system", instrucoes), ("user", estado["mensagem"])]).content}
        return responder

    grafo = StateGraph(Estado)
    grafo.add_node("classificar", classificar)
    grafo.add_node("troca", especialista("Explique a política de troca de sessão do Nosso Cinema."))
    grafo.add_node("duvida", especialista("Responda dúvidas sobre filmes, sessões e preços."))
    grafo.add_node("reclamacao", especialista("Acolha a reclamação e registre um protocolo."))
    grafo.add_edge(START, "classificar")
    grafo.add_conditional_edges("classificar", lambda e: e["assunto"],   # o caminho é decidido pelo código,
                                ["troca", "duvida", "reclamacao"])       # a partir da classificação do LLM
    for no in ("troca", "duvida", "reclamacao"):
        grafo.add_edge(no, END)
    return grafo.compile()
# [/livro:ag_roteamento]

"""Workflow em grafo de estados no LangGraph: o estado é salvo, e o fluxo pausa e retoma onde parou."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel

try:
    from langchain.chat_models import init_chat_model
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
except ImportError:
    from agentic._ausente import END, START, Command, InMemorySaver, StateGraph, init_chat_model, interrupt

from comum.web import http                                   # o cliente HTTP dos exemplos
from agentic.modelos import MODELO_RACIOCINIO

CINEMA = "http://gateway.nosso-cinema"
LIMITE = 100.0                                               # acima disso, uma pessoa aprova


# [livro:ag_grafo]
class Estado(TypedDict):
    compra_id: str
    pedido: str
    valor: float
    decisao: str
    motivo: str


class Decisao(BaseModel):
    decisao: Literal["reembolsar", "recusar"]
    motivo: str


analista = init_chat_model(MODELO_RACIOCINIO).with_structured_output(Decisao)


async def analisar(e: Estado) -> dict:
    compra = (await http.get(f"{CINEMA}/compras/{e['compra_id']}")).json()
    d = await analista.ainvoke(f"Pedido de reembolso: {e['pedido']}\nCompra: {compra}")
    return {"valor": compra["valor"], "decisao": d.decisao, "motivo": d.motivo}


def aprovar(e: Estado) -> dict:
    resposta = interrupt({"compra": e["compra_id"], "valor": e["valor"], "motivo": e["motivo"]})  # pausa
    return {"decisao": "reembolsar" if resposta == "aprovar" else "recusar"}                    # retoma


async def reembolsar(e: Estado) -> dict:
    await http.post(f"{CINEMA}/compras/{e['compra_id']}/reembolsos", json={"motivo": e["motivo"]})
    return {}


async def responder(e: Estado) -> dict:
    await http.post(f"{CINEMA}/compras/{e['compra_id']}/mensagens", json={"decisao": e["decisao"]})
    return {}


def seguir(e: Estado) -> str:
    if e["decisao"] == "recusar":
        return "responder"
    return "aprovar" if e["valor"] > LIMITE else "reembolsar"


g = StateGraph(Estado)
for no in (analisar, aprovar, reembolsar, responder):
    g.add_node(no.__name__, no)
g.add_edge(START, "analisar")
g.add_conditional_edges("analisar", seguir, ["aprovar", "reembolsar", "responder"])
g.add_conditional_edges("aprovar", lambda e: "reembolsar" if e["decisao"] == "reembolsar" else "responder",
                        ["reembolsar", "responder"])
g.add_edge("reembolsar", "responder")
g.add_edge("responder", END)
reembolso = g.compile(checkpointer=InMemorySaver())          # o estado de cada pedido fica salvo


async def pedir(compra_id: str, pedido: str):
    config = {"configurable": {"thread_id": compra_id}}
    return await reembolso.ainvoke({"compra_id": compra_id, "pedido": pedido}, config)


async def decidir(compra_id: str, resposta: str):           # chamado horas depois, por quem aprova
    config = {"configurable": {"thread_id": compra_id}}
    return await reembolso.ainvoke(Command(resume=resposta), config)
# [/livro:ag_grafo]

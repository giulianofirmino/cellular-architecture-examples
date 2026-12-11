"""Padrão ReAct: o modelo raciocina, chama uma ferramenta, observa o resultado e decide de novo."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:
    from agentic._ausente import create_agent, tool

from comum.web import http                                   # o cliente HTTP dos exemplos
from agentic.modelos import MODELO_RACIOCINIO

CINEMA = "http://gateway.nosso-cinema"


# [livro:ag_react]
@tool
async def buscar_sessoes(filme: str, dia: str) -> list[dict]:
    """Lista as sessões do filme no dia: id, horário, sala e formato."""
    return (await http.get(f"{CINEMA}/sessoes", params={"filme": filme, "dia": dia})).json()

@tool
async def assentos_livres(sessao_id: str) -> int:
    """Conta os assentos livres da sessão."""
    return (await http.get(f"{CINEMA}/sessoes/{sessao_id}/assentos-livres")).json()["total"]


agente = create_agent(MODELO_RACIOCINIO, tools=[buscar_sessoes, assentos_livres],
                      system_prompt="Responda sobre sessões do Nosso Cinema consultando as ferramentas.")


async def responder(pergunta: str) -> str:
    """Ex.: 'Tem sessão de Planeta Areia no sábado à noite para quatro pessoas?'"""
    r = await agente.ainvoke({"messages": [{"role": "user", "content": pergunta}]},
                             config={"recursion_limit": 8})              # o limite de passos do ciclo
    return r["messages"][-1].content
# [/livro:ag_react]

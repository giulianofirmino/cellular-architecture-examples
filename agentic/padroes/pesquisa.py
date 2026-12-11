"""Agente de pesquisa: planeja as perguntas, pesquisa cada uma e escreve um relatório com as fontes."""
from __future__ import annotations

import asyncio

from pydantic import BaseModel

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
    from langchain.tools import tool
except ImportError:
    from agentic._ausente import create_agent, init_chat_model, tool

from comum.web import http
from agentic.modelos import MODELO_PLANEJAMENTO, MODELO_RACIOCINIO

DADOS = "http://dados.nosso-cinema"


# [livro:ag_pesquisa]
@tool
async def consultar_vendas(pergunta_sql: str) -> list[dict]:
    """Executa uma consulta de leitura sobre o produto de dados de vendas por sessão."""
    return (await http.post(f"{DADOS}/vendas-por-sessao/consultas", json={"sql": pergunta_sql})).json()


class Perguntas(BaseModel):
    perguntas: list[str]


planejador = init_chat_model(MODELO_PLANEJAMENTO).with_structured_output(Perguntas)
pesquisador = create_agent(MODELO_RACIOCINIO, tools=[consultar_vendas],
                           system_prompt="Responda com números e cite a consulta que usou.")
redator = init_chat_model(MODELO_PLANEJAMENTO)


async def pesquisar(tema: str) -> str:
    plano = await planejador.ainvoke(f"Quais perguntas respondem: {tema}? No máximo cinco.")
    respostas = await asyncio.gather(*[                     # cada pergunta com o seu próprio contexto
        pesquisador.ainvoke({"messages": [{"role": "user", "content": p}]}) for p in plano.perguntas])
    achados = "\n".join(r["messages"][-1].content for r in respostas)
    relatorio = await redator.ainvoke(f"Escreva um relatório sobre {tema}, citando as consultas:\n{achados}")
    return relatorio.content
# [/livro:ag_pesquisa]

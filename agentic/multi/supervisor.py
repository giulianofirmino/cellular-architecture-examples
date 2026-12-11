"""Multiagente com supervisor em LangChain: os especialistas são subagentes, chamados como ferramentas."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:
    from agentic._ausente import create_agent, tool

from agentic.single.conversa import buscar_filmes
from agentic.single.tarefas import assentos_livres, consultar_compra, trocar_sessao
from agentic.modelos import MODELO_RACIOCINIO, MODELO_RAPIDO


# [livro:ag_supervisor]
# cada especialista tem poucas ferramentas e instruções focadas, e o seu próprio contexto
recomendacao = create_agent(model=MODELO_RAPIDO, tools=[buscar_filmes],
                            system_prompt="Recomende filmes em cartaz a partir das sinopses.")
vendas = create_agent(model=MODELO_RACIOCINIO, tools=[consultar_compra, assentos_livres, trocar_sessao],
                      system_prompt="Resolva compras e trocas de sessão, sempre confirmando com o cliente.")

@tool("recomendar_filmes", description="Recomenda filmes em cartaz para o pedido do cliente.")
def chamar_recomendacao(pedido: str) -> str:
    r = recomendacao.invoke({"messages": [{"role": "user", "content": pedido}]})
    return r["messages"][-1].content                          # só o resultado volta ao supervisor

@tool("resolver_compra", description="Consulta ou altera uma compra do cliente.")
def chamar_vendas(pedido: str) -> str:
    r = vendas.invoke({"messages": [{"role": "user", "content": pedido}]})
    return r["messages"][-1].content

supervisor = create_agent(
    model=MODELO_RACIOCINIO, tools=[chamar_recomendacao, chamar_vendas],
    system_prompt="Você coordena o atendimento do Nosso Cinema: entenda o pedido, delegue cada parte "
                  "ao especialista certo e junte as respostas em uma só, curta.")
# [/livro:ag_supervisor]

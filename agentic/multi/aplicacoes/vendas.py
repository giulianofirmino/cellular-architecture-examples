"""Aplicação do agente de vendas: um agente em sua própria aplicação, chamado pela rede por outros agentes."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:
    from agentic._ausente import InMemorySaver, create_agent

from agentic.single.tarefas import assentos_livres, consultar_compra, trocar_sessao
from comum.web import Requisicao, app, json
from agentic.modelos import MODELO_RACIOCINIO


# [livro:ag_multiapp_vendas]
vendas = create_agent(model=MODELO_RACIOCINIO, tools=[consultar_compra, assentos_livres, trocar_sessao],
                      system_prompt="Resolva compras e trocas de sessão, sempre confirmando com o cliente.",
                      checkpointer=InMemorySaver())       # em produção, um checkpointer no banco desta aplicação


@app.post("/agente/mensagens")
async def receber(req: Requisicao):
    m = req.json()
    r = await vendas.ainvoke({"messages": [{"role": "user", "content": m["texto"]}]},
                             config={"configurable": {"thread_id": m["conversa_id"]}})   # a memória é daqui
    return json({"texto": r["messages"][-1].content})


# o cartão do agente, num endereço conhecido: quem o chama descobre o que ele sabe fazer
CARTAO = {
    "name": "Vendas", "version": "1.3.0",
    "description": "Resolve compras e trocas de sessão do Nosso Cinema.",
    "url": "http://agente-vendas.nosso-cinema/agente/mensagens",
    "skills": [{"id": "resolver-compra", "name": "Resolver compra",
                "description": "Consulta ou altera uma compra do cliente, confirmando com ele antes de trocar.",
                "tags": ["compras", "trocas"], "examples": ["Quero trocar minha sessão de sábado"]}],
}


@app.get("/.well-known/agent-card.json")
async def cartao(req: Requisicao):
    return json(CARTAO)
# [/livro:ag_multiapp_vendas]

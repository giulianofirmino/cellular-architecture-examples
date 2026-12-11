"""Agente de execução de tarefas em LangChain: trocar a sessão de um cliente, com aprovação antes de agir."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.agents.middleware import HumanInTheLoopMiddleware
    from langchain.tools import tool
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command
except ImportError:
    from agentic._ausente import Command, HumanInTheLoopMiddleware, InMemorySaver, create_agent, tool

from comum.web import http                                   # o cliente HTTP dos exemplos
from agentic.modelos import MODELO_RACIOCINIO

CINEMA = "http://gateway.nosso-cinema"


# [livro:ag_tarefas_ferramentas]
@tool
async def consultar_compra(compra_id: str) -> dict:
    """Consulta a compra: filme, sessão, assentos, valor e situação."""
    return (await http.get(f"{CINEMA}/compras/{compra_id}")).json()

@tool
async def consultar_politica_troca() -> str:
    """Consulta a política vigente de troca de sessão."""
    return (await http.get(f"{CINEMA}/politicas/troca")).text

@tool
async def assentos_livres(sessao_id: str) -> list[str]:
    """Lista os assentos livres de uma sessão."""
    return (await http.get(f"{CINEMA}/sessoes/{sessao_id}/assentos-livres")).json()

@tool
async def trocar_sessao(compra_id: str, nova_sessao_id: str, assentos: list[str]) -> dict:
    """Troca a sessão de uma compra. Muda o estado do domínio: só depois da confirmação do cliente."""
    r = await http.post(f"{CINEMA}/compras/{compra_id}/troca", json={
        "sessaoId": nova_sessao_id, "assentos": assentos}, headers={"Idempotency-Key": f"troca-{compra_id}"})
    return r.json()
# [/livro:ag_tarefas_ferramentas]


# [livro:ag_tarefas_agente]
agente = create_agent(
    model=MODELO_RACIOCINIO,
    tools=[consultar_compra, consultar_politica_troca, assentos_livres, trocar_sessao],
    system_prompt="Você troca sessões de clientes do Nosso Cinema. Consulte a compra e a política antes "
                  "de propor uma troca, e confirme com o cliente a sessão e os assentos.",
    middleware=[HumanInTheLoopMiddleware(interrupt_on={
        "trocar_sessao": {"allowed_decisions": ["approve", "reject"]},   # ação irreversível: pausa
        "consultar_compra": False, "consultar_politica_troca": False, "assentos_livres": False})],
    checkpointer=InMemorySaver(),                             # o estado sobrevive à pausa
)
# [/livro:ag_tarefas_agente]


# [livro:ag_tarefas_uso]
async def trocar(conversa_id: str, pedido: str, aprovar) -> str:
    config = {"configurable": {"thread_id": conversa_id}, "recursion_limit": 12}   # limite de passos
    r = await agente.ainvoke({"messages": [{"role": "user", "content": pedido}]}, config=config, version="v2")
    while r.interrupts:                                       # o agente parou antes de trocar_sessao
        pedidos = [a for i in r.interrupts for a in i.value["action_requests"]]   # nome, args e descrição
        decisoes = [{"type": "approve"} if await aprovar(a) else
                    {"type": "reject", "message": "O cliente não confirmou a troca."} for a in pedidos]
        r = await agente.ainvoke(Command(resume={"decisions": decisoes}), config=config, version="v2")
    return r.value["messages"][-1].content
# [/livro:ag_tarefas_uso]

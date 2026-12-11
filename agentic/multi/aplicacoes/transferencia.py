"""Transferência entre aplicações: o atendimento passa a conversa, com o histórico, para a aplicação de vendas."""
from __future__ import annotations

try:
    from langchain.tools import ToolRuntime, tool
except ImportError:
    from agentic._ausente import ToolRuntime, tool

from agentic.multi.aplicacoes.vendas import vendas
from comum.web import Requisicao, app, json, http

VENDAS = "http://agente-vendas.nosso-cinema"
CANAL = "http://canal-chat.nosso-cinema"              # o canal de chat do site e do aplicativo


# [livro:ag_multiapp_transferir]
# na aplicação do atendimento: uma ferramenta do agente de atendimento
@tool("transferir_para_vendas", description="Quando o cliente quiser comprar ou trocar ingressos.")
async def transferir_para_vendas(motivo: str, runtime: ToolRuntime) -> str:
    conversa = runtime.config["configurable"]["thread_id"]
    historico = [{"papel": m.type, "texto": m.content} for m in runtime.state["messages"]]
    await http.post(f"{VENDAS}/agente/conversas",                       # o contexto vai junto
                    json={"conversa_id": conversa, "motivo": motivo, "historico": historico})
    await http.put(f"{CANAL}/conversas/{conversa}", json={"agente": VENDAS})   # as próximas mensagens vão a vendas
    return "Conversa transferida para vendas."
# [/livro:ag_multiapp_transferir]


# [livro:ag_multiapp_receber]
# na aplicação de vendas: recebe a conversa e a continua com a sua própria memória
@app.post("/agente/conversas")
async def receber_conversa(req: Requisicao):
    m = req.json()
    config = {"configurable": {"thread_id": m["conversa_id"]}}
    anteriores = [{"role": "user" if h["papel"] == "human" else "assistant", "content": h["texto"]}
                  for h in m["historico"] if h["papel"] in ("human", "ai") and h["texto"]]
    r = await vendas.ainvoke({"messages": anteriores + [{"role": "user", "content":
                                f"Conversa recebida do atendimento. Motivo: {m['motivo']}"}]}, config=config)
    await http.post(f"{CANAL}/conversas/{m['conversa_id']}/mensagens", json={"texto": r["messages"][-1].content})
    return json({"recebida": True})
# [/livro:ag_multiapp_receber]

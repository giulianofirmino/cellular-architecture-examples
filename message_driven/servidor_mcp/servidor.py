"""Servidor MCP em Message-Driven: a API pública para agentes de fora.

O servidor MCP publica o comando no seu canal de saída, sem conhecer o destino, e um padrão reativo o leva ao
canal de entrada de quem executa. O que volta chega ao canal de entrada do servidor MCP, e o consumidor grava
a situação na tabela de tarefas. O agente de fora acompanha a tarefa pelos métodos da extensão Tasks do MCP.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from comum.canais import consumir, publicar
from comum.pendente import pendente

tarefas = pendente("tarefas", "repositório das tarefas no banco do servidor MCP: gravar, obter e atualizar")
COMANDOS = {"trocar_sessao": "TrocarSessao"}                    # a ferramenta e o comando, sem destino


# [livro:md_mcp_chamar]
async def chamar_ferramenta(params: dict) -> dict:              # tools/call de uma ação
    tarefa = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tarefas.gravar(tarefa)                                 # durável antes de responder
    await publicar("mcp.outbound", {"kind": "command", "type": COMANDOS[params["name"]],   # sem destino
                                    "correlationid": tarefa["taskId"], "data": params["arguments"]})
    return {"resultType": "task", "task": tarefa}
# [/livro:md_mcp_chamar]


# [livro:md_mcp_receber]
@consumir("mcp.inbound")                                        # o que volta chega ao canal de entrada
async def ao_receber(m):
    t = await tarefas.obter(m["correlationid"])
    if t is None or t["status"] not in ("working", "input_required"):
        return                                                   # reentrega ou tarefa já encerrada
    if m["kind"] in ("event", "error"):
        t.update(status="completed", result={
            "isError": m["kind"] == "error", "structuredContent": {"tipo": m["type"], **m["data"]},
            "content": [{"type": "text", "text": m["data"].get("motivo", m["type"])}]})
    elif m["kind"] == "question":                               # o domínio precisa de algo para seguir
        t.update(status="input_required", pergunta=m, inputRequests={m["id"]: {
            "method": "elicitation/create",
            "params": {"message": m["data"]["pergunta"], "requestedSchema": m["data"]["esquema"]}}})
    await tarefas.atualizar(t)


async def atualizar_tarefa(params: dict) -> dict:               # tasks/update: a resposta também sai sem destino
    t = await tarefas.obter(params["taskId"])
    p = t["pergunta"]
    await publicar("mcp.outbound", {"kind": "answer", "type": f"{p['type']}Respondida", "inreplyto": p["id"],
                                    "correlationid": t["taskId"],
                                    "data": next(iter(params["inputResponses"].values()))})
    t.update(status="working", pergunta=None, inputRequests=None)
    await tarefas.atualizar(t)
    return {"resultType": "complete"}
# [/livro:md_mcp_receber]

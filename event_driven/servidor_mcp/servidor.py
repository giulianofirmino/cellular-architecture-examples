"""Servidor MCP em Event-Driven: as ações da compra viram ferramentas, e cada chamada longa vira uma tarefa.

A ação é uma chamada ao endpoint da Compra de Ingressos, que aceita o pedido na hora (202) e o conclui
depois. O resultado chega como evento no tópico de saída da Compra, `compra-ingressos.outbound`, e o consumidor do
servidor MCP grava a situação na tabela de tarefas. O agente acompanha a tarefa pelos métodos da extensão
Tasks do MCP (tasks/get e tasks/cancel). A sessão, a inicialização e a negociação da extensão ficam com o
SDK oficial; aqui estão só os métodos.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from comum.canais import consumir
from comum.pendente import pendente
from comum.web import Requisicao, app, http, json

COMPRAS = os.environ.get("COMPRAS", "http://compra-ingressos")
LEITURA = os.environ.get("VAS", "http://meus-ingressos-vas")
tarefas = pendente("tarefas", "repositório das tarefas no banco do servidor MCP: gravar, obter e atualizar")


# [livro:ed_mcp_ferramentas]
FERRAMENTAS = [
    {"name": "consultar_compra", "title": "Consultar compra",
     "description": "Consulta a compra: filme, sessão, assentos, valor e situação.",
     "inputSchema": {"type": "object", "required": ["compraId"], "properties": {"compraId": {"type": "string"}}},
     "annotations": {"readOnlyHint": True}},                     # consulta: lê o modelo de leitura, sem tarefa
    {"name": "trocar_sessao", "title": "Trocar sessão",
     "description": "Troca a sessão de uma compra, depois de o cliente confirmar.",
     "inputSchema": {"type": "object", "required": ["compraId", "sessaoId", "assentos"],
                     "properties": {"compraId": {"type": "string"}, "sessaoId": {"type": "string"},
                                    "assentos": {"type": "array", "items": {"type": "string"}}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True}},
]


async def listar_ferramentas(params: dict) -> dict:             # tools/list
    return {"tools": FERRAMENTAS}
# [/livro:ed_mcp_ferramentas]


# [livro:ed_mcp_chamar]
async def chamar_ferramenta(params: dict) -> dict:              # tools/call
    nome, args = params["name"], params["arguments"]
    if nome == "consultar_compra":                               # a consulta responde na hora
        compra = (await http.get(f"{LEITURA}/compras/{args['compraId']}")).json()
        return {"resultType": "complete", "structuredContent": compra,
                "content": [{"type": "text", "text": f"Compra {compra['compraId']}: {compra['situacao']}"}]}
    tarefa = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "compraId": args["compraId"], "createdAt": datetime.now(timezone.utc).isoformat()}
    await tarefas.gravar(tarefa)                                 # durável antes de responder
    await http.post(f"{COMPRAS}/compras/{args['compraId']}/troca", json=args,   # a Compra aceita com 202
                    headers={"correlationid": tarefa["taskId"], "Idempotency-Key": tarefa["taskId"]})
    return {"resultType": "task", "task": tarefa}               # o agente acompanha com tasks/get
# [/livro:ed_mcp_chamar]


# [livro:ed_mcp_eventos]
@consumir("compra-ingressos.outbound")                                   # o resultado chega como evento da Compra
async def ao_receber(e):
    t = await tarefas.obter(e["correlationid"])
    if t is None or t["status"] != "working":
        return                                                   # evento de outra chamada, ou tarefa encerrada
    t.update(status="completed", lastUpdatedAt=e["time"], result={
        "isError": e["kind"] == "error",                         # a recusa do negócio também conclui a tarefa
        "structuredContent": {"tipo": e["type"], **e["data"]},
        "content": [{"type": "text", "text": e["data"].get("motivo", e["type"])}]})
    await tarefas.atualizar(t)
# [/livro:ed_mcp_eventos]


# [livro:ed_mcp_tarefas]
async def obter_tarefa(params: dict) -> dict:                   # tasks/get: só lê a tabela
    return {"resultType": "complete", **await tarefas.obter(params["taskId"])}


async def cancelar_tarefa(params: dict) -> dict:                # tasks/cancel: a desistência é outra chamada
    t = await tarefas.obter(params["taskId"])
    await http.delete(f"{COMPRAS}/compras/{t['compraId']}/troca",
                      headers={"correlationid": t["taskId"], "Idempotency-Key": f"cancelar:{t['taskId']}"})
    t.update(status="cancelled")
    await tarefas.atualizar(t)
    return {"resultType": "complete"}


METODOS = {"tools/list": listar_ferramentas, "tools/call": chamar_ferramenta,
           "tasks/get": obter_tarefa, "tasks/cancel": cancelar_tarefa}


@app.post("/mcp")                                               # o endpoint MCP: JSON-RPC
async def mcp(req: Requisicao):
    m = req.json()
    return json({"jsonrpc": "2.0", "id": m["id"], "result": await METODOS[m["method"]](m.get("params", {}))})
# [/livro:ed_mcp_tarefas]

"""Servidor MCP em Command-Driven: a API pública para agentes de fora.

O comando vai direto à caixa de entrada de quem executa, com o webhook do servidor MCP no `replyto`. O que
volta, um evento, um erro ou uma pergunta, chega pelo webhook, e uma Projection grava a situação na tabela de
tarefas. O agente de fora acompanha a tarefa pelos métodos da extensão Tasks do MCP. As ferramentas e o
endpoint JSON-RPC são os mesmos do exemplo de Event-Driven.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from comum.caixas import comando
from comum.pendente import pendente
from comum.web import Requisicao, app, resposta

SOURCE = "mcp-publico"
WEBHOOK = os.environ.get("MCP", "https://mcp.nossocinema.com.br") + "/callbacks/respostas"
caixas = pendente("caixas", "Caixas (comum.caixas) sobre o canal AMQP do servidor MCP")
tarefas = pendente("tarefas", "repositório das tarefas no banco do servidor MCP: gravar, obter e atualizar")
DESTINOS = {"trocar_sessao": ("compra-ingressos.inbound", "TrocarSessao")}   # a ferramenta, a caixa e o comando


# [livro:cd_mcp_chamar]
async def chamar_ferramenta(params: dict) -> dict:              # tools/call de uma ação
    caixa, tipo = DESTINOS[params["name"]]
    tarefa = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tarefas.gravar(tarefa)                                 # durável antes de responder
    await caixas.enviar(caixa, comando(tipo, params["arguments"], tarefa["taskId"], SOURCE,
                                       responder_a=WEBHOOK))     # a resposta volta ao webhook
    return {"resultType": "task", "task": tarefa}
# [/livro:cd_mcp_chamar]


# [livro:cd_mcp_webhook]
@app.post("/callbacks/respostas")                               # a Projection: o que volta atualiza a tarefa
async def ao_responder(req: Requisicao):
    m = req.json()
    t = await tarefas.obter(m["correlationid"])
    if t is None or t["status"] not in ("working", "input_required"):
        return resposta(204)                                     # reentrega ou tarefa já encerrada
    if m["kind"] in ("event", "error"):                         # o erro de negócio também conclui a tarefa
        t.update(status="completed", result={
            "isError": m["kind"] == "error", "structuredContent": {"tipo": m["type"], **m["data"]},
            "content": [{"type": "text", "text": m["data"].get("motivo", m["type"])}]})
    elif m["kind"] == "question":                               # o domínio precisa de algo para seguir
        t.update(status="input_required", pergunta=m, inputRequests={m["id"]: {
            "method": "elicitation/create",
            "params": {"message": m["data"]["pergunta"], "requestedSchema": m["data"]["esquema"]}}})
    await tarefas.atualizar(t)
    return resposta(204)


async def atualizar_tarefa(params: dict) -> dict:               # tasks/update: a resposta do agente de fora
    t = await tarefas.obter(params["taskId"])
    p = t["pergunta"]
    resposta_ = {**comando(f"{p['type']}Respondida", next(iter(params["inputResponses"].values())),
                           t["taskId"], SOURCE, responder_a=WEBHOOK), "kind": "answer", "inreplyto": p["id"]}
    await caixas.enviar(p["replyto"], resposta_)                 # volta à caixa de quem perguntou
    t.update(status="working", pergunta=None, inputRequests=None)
    await tarefas.atualizar(t)
    return {"resultType": "complete"}
# [/livro:cd_mcp_webhook]

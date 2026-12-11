"""Servidor MCP em Signal-Driven: a API pública para agentes de fora, como uma célula da plataforma.

As ferramentas não são escritas à mão: são as ações que a plataforma entrega à célula do servidor MCP pelo
interesse no grupo de contextos público. Chamar uma ferramenta é emitir o comando, e o que ele produz chega
ao `signals.on` da célula, já correlacionado à tarefa. Quando o grupo ganha uma ação, a lista de ferramentas
muda, e os agentes de fora são avisados.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from comum.pendente import pendente
from signals import Cell, Signal, SignalClient

tarefas = pendente("tarefas", "repositório das tarefas no banco do servidor MCP: gravar, obter e atualizar")
avisar = pendente("avisar", "envia notifications/tools/list_changed às sessões MCP abertas")


# [livro:sd_mcp_celula]
MCP_PUBLICO = (Cell.named("mcp-publico")
                   .interested_in("*", context_group="Publico", kind="command"))   # só as ações públicas


async def conectar() -> SignalClient:
    signals = await SignalClient.connect(MCP_PUBLICO)
    for produzido in {p for a in signals.actions for p in a["produces"]}:
        signals.on(produzido, concluir)                          # o que cada ação produz encerra a tarefa
    signals.start()
    return signals


def listar_ferramentas(signals: SignalClient) -> dict:          # tools/list: as ações viram ferramentas
    return {"tools": [{"name": a["name"], "description": a["description"], "inputSchema": a["input_schema"]}
                      for a in signals.actions]}
# [/livro:sd_mcp_celula]


# [livro:sd_mcp_chamar]
async def chamar_ferramenta(signals: SignalClient, params: dict) -> dict:   # tools/call
    tarefa = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tarefas.gravar(tarefa)                                 # durável antes de responder
    await signals.emit(Signal.command(params["name"], correlationid=tarefa["taskId"],
                                      data=params["arguments"]))  # o Signal Client valida contra o schema
    return {"resultType": "task", "task": tarefa}


async def concluir(s: Signal) -> None:                          # o evento, o resultado ou o erro da ação
    t = await tarefas.obter(s.correlationid)
    if t is None or t["status"] != "working":
        return
    t.update(status="completed", result={
        "isError": s.kind == "error", "structuredContent": {"tipo": s.type, **s.data},
        "content": [{"type": "text", "text": s.data.get("motivo", s.type)}]})
    await tarefas.atualizar(t)


async def ao_mudar_acoes(signals: SignalClient) -> None:        # nova geração da declaração da célula
    signals.atualizar()
    await avisar("notifications/tools/list_changed")             # os agentes de fora listam de novo
# [/livro:sd_mcp_chamar]

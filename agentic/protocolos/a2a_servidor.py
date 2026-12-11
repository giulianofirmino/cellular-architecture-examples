"""A2A Server: o agente de atendimento exposto a agentes de fora, com o protocolo A2A completo.

Por dentro, a pergunta segue a arquitetura em que o agente está (uma chamada, um comando, uma mensagem ou um
sinal), e a resposta volta pelo mesmo caminho. Na borda, o A2A Server guarda cada pedido como uma tarefa e a
acompanha até o fim: quem pede consulta a tarefa, assina as atualizações por streaming ou recebe cada
mudança no seu webhook. Os métodos são os do protocolo, em JSON-RPC.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable
from uuid import uuid4

from comum.pendente import pendente
from comum.web import Requisicao, app, http, json, resposta

tarefas = pendente("tarefas", "repositório das tarefas no banco do A2A Server: gravar, obter, "
                              "em_andamento(contextId) e atualizar")
TERMINAIS = {"completed", "failed", "canceled", "rejected"}


# [livro:a2a_server_cartao]
CARTAO = {                                                   # publicado em /.well-known/agent-card.json
    "protocolVersion": "0.3.0", "name": "Atendimento Nosso Cinema", "version": "1.4.0",
    "description": "Tira dúvidas sobre filmes e sessões e troca a sessão de uma compra.",
    "url": "https://a2a.nossocinema.com.br/", "preferredTransport": "JSONRPC",
    "capabilities": {"streaming": True, "pushNotifications": True, "stateTransitionHistory": True},
    "defaultInputModes": ["text/plain", "application/json"], "defaultOutputModes": ["text/plain", "application/json"],
    "securitySchemes": {"oauth": {"type": "oauth2", "flows": {"clientCredentials": {
        "tokenUrl": "https://auth.nossocinema.com.br/token", "scopes": {"atendimento": "conversar com o agente"}}}}},
    "security": [{"oauth": ["atendimento"]}],
    "skills": [
        {"id": "duvidas", "name": "Dúvidas sobre filmes e sessões", "tags": ["filmes", "sessões"],
         "description": "Responde sobre filmes em cartaz, horários e políticas.",
         "examples": ["Tem sessão legendada no sábado à noite?"]},
        {"id": "trocar-sessao", "name": "Trocar sessão", "tags": ["compras"],
         "description": "Troca a sessão de uma compra, depois de confirmar com o cliente.",
         "examples": ["Quero trocar a compra c-88 para a sessão das 21h."]}],
}


@app.get("/.well-known/agent-card.json")                     # a descoberta, como no MCP
async def cartao(req: Requisicao):
    return json(CARTAO)
# [/livro:a2a_server_cartao]


# [livro:a2a_server_tarefas]
Encaminhar = Callable[[dict, dict], Awaitable[None]]         # leva a pergunta ao agente, pela arquitetura


class A2AServer:
    def __init__(self, encaminhar: Encaminhar):
        self.encaminhar = encaminhar
        self.assinantes: dict[str, list[asyncio.Queue]] = {}  # streams abertos nesta réplica

    async def enviar(self, p: dict) -> dict:                 # message/send e message/stream
        m = p["message"]
        t = await tarefas.obter(m["taskId"]) if m.get("taskId") else {  # continua a tarefa ou cria uma
            "kind": "task", "id": str(uuid4()), "contextId": m.get("contextId") or str(uuid4()),
            "status": {"state": "submitted"}, "history": [], "artifacts": []}
        t["history"].append(m)
        if cfg := p.get("configuration", {}).get("pushNotificationConfig"):
            t["push"] = cfg                                  # o webhook de quem pede, com o seu token
        await self.mudar(t, "working")                       # durável antes de encaminhar
        await self.encaminhar(t, m)
        return t

    async def ao_responder(self, msg: dict) -> None:         # o que volta da arquitetura
        t = await tarefas.em_andamento(msg["correlationid"]) # a conversa é o contextId da tarefa
        if t is None:
            return                                           # reentrega, ou tarefa já encerrada
        fala = {"kind": "message", "messageId": msg["id"], "role": "agent", "taskId": t["id"],
                "contextId": t["contextId"], "parts": [{"kind": "text", "text": msg["data"].get("texto", "")}]}
        if msg["kind"] == "answer":                          # a resposta vira o artefato da tarefa
            t["artifacts"].append({"artifactId": msg["id"], "name": "resposta", "parts": [
                {"kind": "text", "text": msg["data"]["texto"]},
                {"kind": "data", "data": {k: v for k, v in msg["data"].items() if k != "texto"}}]})
            await self.mudar(t, "completed", fala)
        elif msg["kind"] == "question":                      # o agente precisa de algo: a tarefa espera
            await self.mudar(t, "input-required", fala)
        else:                                                # error
            await self.mudar(t, "failed", fala)

    async def mudar(self, t: dict, estado: str, fala: dict | None = None) -> None:
        t["status"] = {"state": estado, "timestamp": datetime.now(timezone.utc).isoformat(), "message": fala}
        if fala:
            t["history"].append(fala)
        await tarefas.atualizar(t)
        atualizacao = {"kind": "status-update", "taskId": t["id"], "contextId": t["contextId"],
                       "status": t["status"], "final": estado in TERMINAIS or estado == "input-required"}
        for fila in self.assinantes.get(t["id"], []):        # streaming: quem assinou recebe na hora
            fila.put_nowait(atualizacao)
        if push := t.get("push"):                            # push: o webhook de quem pede
            await http.post(push["url"], json=atualizacao, headers={"X-A2A-Notification-Token": push.get("token", "")})
# [/livro:a2a_server_tarefas]


# [livro:a2a_server_metodos]
    async def obter(self, p: dict) -> dict:                  # tasks/get: só lê a tarefa
        t = await tarefas.obter(p["id"])
        return {**t, "history": t["history"][-p.get("historyLength", len(t["history"])):]}

    async def cancelar(self, p: dict) -> dict:               # tasks/cancel
        t = await tarefas.obter(p["id"])
        if t["status"]["state"] not in TERMINAIS:
            await self.mudar(t, "canceled")
        return t

    async def configurar_push(self, p: dict) -> dict:        # tasks/pushNotificationConfig/set
        t = await tarefas.obter(p["taskId"])
        t["push"] = p["pushNotificationConfig"]
        await tarefas.atualizar(t)
        return p

    async def acompanhar(self, t: dict):                     # message/stream e tasks/resubscribe: SSE
        fila: asyncio.Queue = asyncio.Queue()
        self.assinantes.setdefault(t["id"], []).append(fila)
        yield t
        while t["status"]["state"] not in TERMINAIS | {"input-required"}:
            atualizacao = await fila.get()
            t["status"] = atualizacao["status"]
            yield atualizacao
        self.assinantes[t["id"]].remove(fila)

    def publicar(self) -> None:
        metodos = {"message/send": self.enviar, "tasks/get": self.obter, "tasks/cancel": self.cancelar,
                   "tasks/pushNotificationConfig/set": self.configurar_push}

        @app.post("/")                                       # o endpoint JSON-RPC do cartão
        async def jsonrpc(req: Requisicao):
            m = req.json()
            if m["method"] in ("message/stream", "tasks/resubscribe"):
                t = await (self.enviar(m["params"]) if m["method"] == "message/stream"
                           else tarefas.obter(m["params"]["id"]))
                eventos = ({"jsonrpc": "2.0", "id": m["id"], "result": e} async for e in self.acompanhar(t))
                return resposta(200, eventos, {"Content-Type": "text/event-stream"})
            return json({"jsonrpc": "2.0", "id": m["id"], "result": await metodos[m["method"]](m["params"])})
# [/livro:a2a_server_metodos]

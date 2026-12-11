"""HTTP sem amarrar a um framework.

`app` registra rotas com `@app.get(...)` e `@app.post(...)`; o handler recebe uma
`Requisicao` e devolve uma `Resposta`. Na implementação, `app` é adaptado ao servidor
escolhido (Starlette, FastAPI, aiohttp, http.server...). `http` é o cliente HTTP
(httpx, aiohttp ou urllib, conforme a plataforma).

O corpo de uma `Resposta` pode ser um iterador assíncrono: o adaptador envia cada parte
assim que ela é produzida (Server-Sent Events, por exemplo). `em_segundo_plano(...)` continua
um trabalho depois que a resposta já foi enviada (o 202 seguido de callback).
"""
from __future__ import annotations

import asyncio
import json as _json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from comum.pendente import pendente


@dataclass
class Requisicao:
    params: dict = field(default_factory=dict)
    query: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)
    body: bytes = b""
    cliente_id: str | None = None
    usuario_id: str | None = None
    cinema_id: str | None = None
    cliente: Any = None

    def json(self) -> Any:
        return _json.loads(self.body or b"null")


@dataclass
class Resposta:
    status: int = 200
    corpo: Any = None
    headers: dict = field(default_factory=dict)


def resposta(status: int = 200, corpo: Any = None, headers: dict | None = None) -> Resposta:
    return Resposta(status, corpo, headers or {})


def json(dados: Any, status: int = 200) -> Resposta:
    return Resposta(status, dados, {"Content-Type": "application/json"})


def html(texto: str, status: int = 200) -> Resposta:
    return Resposta(status, texto, {"Content-Type": "text/html; charset=utf-8"})


Handler = Callable[[Requisicao], Awaitable[Resposta]]


class App:
    """Tabela de rotas; o adaptador do servidor lê `rotas` e despacha as requisições."""

    def __init__(self):
        self.rotas: list[tuple[str, str, Handler]] = []

    def _rota(self, metodo: str, caminho: str):
        def registrar(handler: Handler) -> Handler:
            self.rotas.append((metodo, caminho, handler))
            return handler
        return registrar

    def get(self, caminho: str):
        return self._rota("GET", caminho)

    def post(self, caminho: str):
        return self._rota("POST", caminho)

    def put(self, caminho: str):
        return self._rota("PUT", caminho)

    def query(self, caminho: str):
        """O método QUERY (RFC 10008): seguro e idempotente, com a consulta no corpo."""
        return self._rota("QUERY", caminho)


app = App()
http = pendente("http", "cliente HTTP assíncrono: get/post com headers, params, json e timeout; "
                        "resposta com status, ok, json() e text; levanta erro para status >= 400")

_tarefas: set = set()


def em_segundo_plano(trabalho) -> None:
    """Executa a corrotina depois de responder, guardando a referência até que termine."""
    tarefa = asyncio.get_running_loop().create_task(trabalho)
    _tarefas.add(tarefa)
    tarefa.add_done_callback(_tarefas.discard)
json_dumps = _json.dumps
json_loads = _json.loads

from __future__ import annotations

import asyncio
import json as _json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from common.pending import pending


@dataclass
class Request:
    params: dict = field(default_factory=dict)
    query: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)
    body: bytes = b""
    customer_id: str | None = None
    user_id: str | None = None
    cinema_id: str | None = None
    customer: Any = None

    def json(self) -> Any:
        return _json.loads(self.body or b"null")


@dataclass
class Response:
    status: int = 200
    body: Any = None
    headers: dict = field(default_factory=dict)


def response(status: int = 200, body: Any = None, headers: dict | None = None) -> Response:
    return Response(status, body, headers or {})


def json(payload: Any, status: int = 200) -> Response:
    return Response(status, payload, {"Content-Type": "application/json"})


def html(text: str, status: int = 200) -> Response:
    return Response(status, text, {"Content-Type": "text/html; charset=utf-8"})


Handler = Callable[[Request], Awaitable[Response]]


class App:
    def __init__(self):
        self.routes: list[tuple[str, str, Handler]] = []

    def _route(self, method: str, path: str):
        def record(handler: Handler) -> Handler:
            self.routes.append((method, path, handler))
            return handler
        return record

    def get(self, path: str):
        return self._route("GET", path)

    def post(self, path: str):
        return self._route("POST", path)

    def put(self, path: str):
        return self._route("PUT", path)

    def query(self, path: str):
        return self._route("QUERY", path)


app = App()
http = pending("http", "async HTTP client: get/post with headers, params, json and timeout; "
                        "response with status, ok, json() and text; raises an error for status >= 400")

_tasks: set = set()


def in_background(work) -> None:
    task = asyncio.get_running_loop().create_task(work)
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
json_dumps = _json.dumps
json_loads = _json.loads

from __future__ import annotations

import argparse
import asyncio
import importlib
import inspect
import json
import re
import sys
import traceback
from urllib.parse import parse_qs, unquote, urlsplit

from common.web import Request, Response, app
from our_cinema.common.model import BusinessRule

REASONS = {200: "OK", 201: "Created", 202: "Accepted", 204: "No Content", 400: "Bad Request",
           404: "Not Found", 405: "Method Not Allowed", 409: "Conflict", 422: "Unprocessable Entity",
           500: "Internal Server Error"}
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, QUERY, OPTIONS"}


def default(path: str) -> re.Pattern:
    return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", path.rstrip("/") or "/") + "/?$")


class Router:
    def __init__(self, routes):
        self.routes = [(method, path, default(path), handler) for method, path, handler in routes]

    def find(self, method: str, path: str):
        allowed = False
        for m, _, p, handler in self.routes:
            found = p.match(path)
            if found:
                if m == method:
                    return handler, {k: unquote(v) for k, v in found.groupdict().items()}
                allowed = True
        return (405 if allowed else 404), None


def body_at_bytes(resp: Response) -> tuple[bytes, str]:
    kind = resp.headers.get("Content-Type")
    body = resp.body
    if body is None:
        return b"", kind or "text/plain"
    if isinstance(body, bytes):
        return body, kind or "application/octet-stream"
    if isinstance(body, str):
        return body.encode(), kind or "text/plain; charset=utf-8"
    return json.dumps(body, ensure_ascii=False, default=str).encode(), "application/json"


async def write(writer, status: int, body: bytes = b"", headers: dict | None = None):
    cab = {**CORS, **(headers or {}), "Content-Length": str(len(body)), "Connection": "close"}
    lines = [f"HTTP/1.1 {status} {REASONS.get(status, '')}"] + [f"{k}: {v}" for k, v in cab.items()]
    writer.write(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
    await writer.drain()


async def write_flow(writer, status: int, parts, headers: dict):
    cab = {**CORS, **headers, "Cache-Control": "no-cache", "Connection": "close"}
    lines = [f"HTTP/1.1 {status} {REASONS.get(status, '')}"] + [f"{k}: {v}" for k, v in cab.items()]
    writer.write(("\r\n".join(lines) + "\r\n\r\n").encode())
    async for part in parts:
        writer.write(part if isinstance(part, bytes) else str(part).encode())
        await writer.drain()


def create_service(router: Router):
    async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            first = await reader.readline()
            if not first:
                return
            method, target, _ = first.decode().split(" ", 2)
            headers = {}
            while (line := await reader.readline()) not in (b"\r\n", b"\n", b""):
                name, _, amount = line.decode().partition(":")
                headers[name.strip().lower()] = amount.strip()
            body = await reader.readexactly(int(headers.get("content-length", 0) or 0))
            url = urlsplit(target)
            path = url.path

            if method == "OPTIONS":
                return await write(writer, 204)
            if path == "/_routes":
                items = [{"method": m, "path": c} for m, c, _, _ in router.routes]
                return await write(writer, 200, json.dumps(items).encode(), {"Content-Type": "application/json"})

            handler, params = router.find(method, path)
            if params is None:
                return await write(writer, handler, json.dumps({"message": REASONS[handler]}).encode(),
                                      {"Content-Type": "application/json"})
            req = Request(params=params, query={k: v[0] for k, v in parse_qs(url.query).items()},
                             headers=headers, body=body, customer_id=headers.get("x-customer-id"),
                             user_id=headers.get("x-user-id"), cinema_id=headers.get("x-cinema-id"))
            try:
                resp = await handler(req)
            except BusinessRule as refusal:
                resp = Response(422, {"code": getattr(refusal, "code", type(refusal).__name__), "message": str(refusal)})
            except (KeyError, ValueError, json.JSONDecodeError) as error:
                resp = Response(400, {"message": f"invalid request: {error!r}"})
            if inspect.isasyncgen(resp.body) or hasattr(resp.body, "__aiter__"):
                return await write_flow(writer, resp.status, resp.body, resp.headers)
            payload, kind = body_at_bytes(resp)
            await write(writer, resp.status, payload, {**resp.headers, "Content-Type": kind})
        except Exception as error:  # noqa: BLE001
            traceback.print_exc()
            try:
                await write(writer, 500, json.dumps({"message": repr(error)}).encode(),
                               {"Content-Type": "application/json"})
            except Exception:  # noqa: BLE001
                pass
        finally:
            writer.close()
    return serve


async def serve(module: str, port: int):
    build = importlib.import_module(module).build
    result = build()
    if inspect.isawaitable(result):
        await result
    router = Router(app.routes)
    server = await asyncio.start_server(create_service(router), "0.0.0.0", port)
    print(f"[lab] {module} listening on port {port} ({len(app.routes)} routes)", flush=True)
    for method, path, _, _ in router.routes:
        print(f"    {method:6} {path}", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    arguments.add_argument("module")
    arguments.add_argument("--port", type=int, default=8000)
    a = arguments.parse_args()
    sys.path.insert(0, ".")
    asyncio.run(serve(a.module, a.port))

"""Servidor HTTP do laboratório: o adaptador de servidor para `comum.web.app`, só com a biblioteca padrão.

Nos exemplos do livro, `comum.web.app` só registra rotas (`@app.get`, `@app.post`...) e deixa o
servidor em aberto, para não amarrar o código a um framework. Aqui está um servidor mínimo que lê
essas rotas e responde a elas, o bastante para testar as aplicações no laboratório.

    python -m laboratorio.servidor laboratorio.apps.monolithic --porta 8000

O módulo indicado precisa ter uma função `montar()` que registra as rotas em `comum.web.app`.
Rotas extras do laboratório:
    GET /_saude   responde 200 quando a aplicação está no ar
    GET /_rotas   lista as rotas registradas
"""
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

from comum.web import Requisicao, Resposta, app
from nosso_cinema.comum.modelo import RegraDeNegocio

MOTIVOS = {200: "OK", 201: "Created", 202: "Accepted", 204: "No Content", 400: "Bad Request",
           404: "Not Found", 405: "Method Not Allowed", 409: "Conflict", 422: "Unprocessable Entity",
           500: "Internal Server Error"}
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, QUERY, OPTIONS"}


def padrao(caminho: str) -> re.Pattern:
    """/compras/{id}/assentos -> ^/compras/(?P<id>[^/]+)/assentos$"""
    return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", caminho.rstrip("/") or "/") + "/?$")


class Roteador:
    def __init__(self, rotas):
        self.rotas = [(metodo, caminho, padrao(caminho), handler) for metodo, caminho, handler in rotas]

    def achar(self, metodo: str, caminho: str):
        permitidos = False
        for m, _, p, handler in self.rotas:
            achou = p.match(caminho)
            if achou:
                if m == metodo:
                    return handler, {k: unquote(v) for k, v in achou.groupdict().items()}
                permitidos = True
        return (405 if permitidos else 404), None


def corpo_em_bytes(resp: Resposta) -> tuple[bytes, str]:
    tipo = resp.headers.get("Content-Type")
    corpo = resp.corpo
    if corpo is None:
        return b"", tipo or "text/plain"
    if isinstance(corpo, bytes):
        return corpo, tipo or "application/octet-stream"
    if isinstance(corpo, str):
        return corpo.encode(), tipo or "text/plain; charset=utf-8"
    return json.dumps(corpo, ensure_ascii=False, default=str).encode(), "application/json"


async def escrever(writer, status: int, corpo: bytes = b"", headers: dict | None = None):
    cab = {**CORS, **(headers or {}), "Content-Length": str(len(corpo)), "Connection": "close"}
    linhas = [f"HTTP/1.1 {status} {MOTIVOS.get(status, '')}"] + [f"{k}: {v}" for k, v in cab.items()]
    writer.write(("\r\n".join(linhas) + "\r\n\r\n").encode() + corpo)
    await writer.drain()


async def escrever_fluxo(writer, status: int, partes, headers: dict):
    """Corpo como iterador assíncrono (Server-Sent Events, por exemplo): envia cada parte na hora."""
    cab = {**CORS, **headers, "Cache-Control": "no-cache", "Connection": "close"}
    linhas = [f"HTTP/1.1 {status} {MOTIVOS.get(status, '')}"] + [f"{k}: {v}" for k, v in cab.items()]
    writer.write(("\r\n".join(linhas) + "\r\n\r\n").encode())
    async for parte in partes:
        writer.write(parte if isinstance(parte, bytes) else str(parte).encode())
        await writer.drain()


def criar_atendimento(roteador: Roteador):
    async def atender(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            primeira = await reader.readline()
            if not primeira:
                return
            metodo, alvo, _ = primeira.decode().split(" ", 2)
            headers = {}
            while (linha := await reader.readline()) not in (b"\r\n", b"\n", b""):
                nome, _, valor = linha.decode().partition(":")
                headers[nome.strip().lower()] = valor.strip()
            corpo = await reader.readexactly(int(headers.get("content-length", 0) or 0))
            url = urlsplit(alvo)
            caminho = url.path

            if metodo == "OPTIONS":
                return await escrever(writer, 204)
            if caminho == "/_saude":
                return await escrever(writer, 200, b'{"status":"ok"}', {"Content-Type": "application/json"})
            if caminho == "/_rotas":
                lista = [{"metodo": m, "caminho": c} for m, c, _, _ in roteador.rotas]
                return await escrever(writer, 200, json.dumps(lista).encode(), {"Content-Type": "application/json"})

            handler, params = roteador.achar(metodo, caminho)
            if params is None:
                return await escrever(writer, handler, json.dumps({"message": MOTIVOS[handler]}).encode(),
                                      {"Content-Type": "application/json"})
            req = Requisicao(params=params, query={k: v[0] for k, v in parse_qs(url.query).items()},
                             headers=headers, body=corpo, cliente_id=headers.get("x-cliente-id"),
                             usuario_id=headers.get("x-usuario-id"), cinema_id=headers.get("x-cinema-id"))
            try:
                resp = await handler(req)
            except RegraDeNegocio as recusa:     # recusa de negócio que a rota não tratou: 422
                resp = Resposta(422, {"code": getattr(recusa, "codigo", type(recusa).__name__), "message": str(recusa)})
            except (KeyError, ValueError, json.JSONDecodeError) as erro:
                resp = Resposta(400, {"message": f"requisição inválida: {erro!r}"})
            if inspect.isasyncgen(resp.corpo) or hasattr(resp.corpo, "__aiter__"):
                return await escrever_fluxo(writer, resp.status, resp.corpo, resp.headers)
            dados, tipo = corpo_em_bytes(resp)
            await escrever(writer, resp.status, dados, {**resp.headers, "Content-Type": tipo})
        except Exception as erro:  # noqa: BLE001
            traceback.print_exc()
            try:
                await escrever(writer, 500, json.dumps({"message": repr(erro)}).encode(),
                               {"Content-Type": "application/json"})
            except Exception:  # noqa: BLE001
                pass
        finally:
            writer.close()
    return atender


async def servir(modulo: str, porta: int):
    montar = importlib.import_module(modulo).montar
    resultado = montar()
    if inspect.isawaitable(resultado):
        await resultado
    roteador = Roteador(app.rotas)
    servidor = await asyncio.start_server(criar_atendimento(roteador), "0.0.0.0", porta)
    print(f"[laboratório] {modulo} no ar em http://localhost:{porta}  ({len(app.rotas)} rotas)", flush=True)
    for metodo, caminho, _, _ in roteador.rotas:
        print(f"    {metodo:6} {caminho}", flush=True)
    async with servidor:
        await servidor.serve_forever()


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    argumentos.add_argument("modulo")
    argumentos.add_argument("--porta", type=int, default=8000)
    a = argumentos.parse_args()
    sys.path.insert(0, ".")
    asyncio.run(servir(a.modulo, a.porta))

"""Notification Cell para interfaces de usuário: a saída por SSE e as entradas de cada estilo."""
from __future__ import annotations

import asyncio

from comum.canais import consumir
from comum.web import app, json_dumps, resposta

from ..aplicacao.avisar import Avisar


class TelasSse:
    """Porta Telas: uma conexão Server-Sent Events aberta por compra."""

    # [livro:235]
    def __init__(self):
        self.telas: dict[str, asyncio.Queue] = {}         # compraId -> conexão aberta

        @app.get("/notificacoes/{compraId}")
        async def abrir(req):
            compra_id = req.params["compraId"]
            fila = self.telas[compra_id] = asyncio.Queue()
            async def eventos():
                try:
                    while True:
                        yield f"data: {json_dumps(await fila.get())}\n\n"
                finally:
                    self.telas.pop(compra_id, None)      # a tela fechou a conexão
            return resposta(200, eventos(), {"Content-Type": "text/event-stream"})

    def enviar(self, compra_id, dados):
        if compra_id in self.telas:
            self.telas[compra_id].put_nowait(dados)
    # [/livro:235]


def request_driven(avisar: Avisar):
    # [livro:236]
    @app.post("/notificacoes")
    async def notificar(req):
        n = req.json()
        await avisar.executar(n["compraId"], n)
        return resposta(200)
    # [/livro:236]


def canal_de_entrada(avisar: Avisar):
    # [livro:237]
    consumir("notificacoes-ui.inbound", lambda n: avisar.executar(n["data"]["compraId"], n["data"]))
    # [/livro:237]


def signal_driven(avisar: Avisar, signals):
    # [livro:238]
    signals.on("CompraAtualizada", lambda n: avisar.executar(n.get("compraId"), n.data))
    # [/livro:238]

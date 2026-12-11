"""Notification Cell para sistemas externos: a saída REST para os parceiros e as entradas de cada estilo."""
from __future__ import annotations

from comum.canais import consumir
from comum.web import app, http, resposta

from ..aplicacao.entregar import Entregar


class ParceirosRest:
    # [livro:239]
    async def chamar(self, assinatura, tipo, dados):
        await http.post(assinatura.url, json={"type": tipo, "data": dados},
                        headers={"Authorization": f"Bearer {assinatura.token}"})
    # [/livro:239]


def job(entregar: Entregar):
    # [livro:239]
    @app.post("/entregas/repeticoes")                               # acionado por um Job
    async def repetir(req):
        await entregar.repetir()
        return resposta(200)
    # [/livro:239]


def request_driven(entregar: Entregar):
    # [livro:240]
    @app.post("/notificacoes")
    async def notificar(req):
        n = req.json()
        await entregar.executar(n["type"], n["data"])
        return resposta(200)
    # [/livro:240]


def canal_de_entrada(entregar: Entregar):
    # [livro:241]
    consumir("notificacoes-parceiros.inbound", lambda n: entregar.executar(n["type"], n["data"]))
    # [/livro:241]


def signal_driven(entregar: Entregar, signals):
    # [livro:242]
    signals.on("CompraAtualizada", lambda n: entregar.executar(n.type, n.data))
    # [/livro:242]

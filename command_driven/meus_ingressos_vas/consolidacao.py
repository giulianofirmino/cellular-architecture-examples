"""VAS Meus Ingressos como consolidador: as respostas das SAGAs chegam ao seu webhook.

Quem conduz a SAGA (o Orchestration Control da Compra de Ingressos) reúne, ao longo do fluxo, os
dados de todas as etapas. Quando a mesma visão serve a mais de um BFF, os BFFs mandam o comando pelo VAS, que
informa no `replyto` o seu próprio webhook: a resposta final da SAGA chega ao VAS, que a
grava no seu modelo de leitura e passa a ser a base de consulta dos BFFs. Quem recebe pelo webhook é
uma Projection: ela grava a resposta e envia a notificação à interface.
"""
from __future__ import annotations

import os
from uuid import uuid4

from comum.caixas import Caixas, comando
from comum.canais import publicar
from comum.web import app, json, resposta

WEBHOOK_VAS = os.environ.get("MEUS_INGRESSOS", "https://meus-ingressos.nossocinema.internal") + "/callbacks/compras"


class LeituraDasCompras:
    """O modelo de leitura do VAS (em produção, no banco do VAS)."""

    def __init__(self):
        self._compras: dict[str, dict] = {}

    async def gravar(self, compra_id: str, situacao: str, dados: dict) -> None:
        self._compras[compra_id] = {**self._compras.get(compra_id, {}), **dados, "situacao": situacao}

    async def buscar(self, compra_id: str) -> dict | None:
        return self._compras.get(compra_id)


# [livro:cd_bff_replyto_vas]
def rotas_de_comando(caixas: Caixas):
    @app.post("/compras")                              # os BFFs mandam o comando pelo VAS
    async def criar_compra(req):
        correlacao = req.headers.get("x-correlation-id") or str(uuid4())
        cmd = comando("CriarCompra", req.json(), correlacao, "meus-ingressos-vas",
                      responder_a=WEBHOOK_VAS)         # o evento final da SAGA volta ao VAS
        await caixas.enviar("compra-ingressos.inbound", cmd)
        return json({"correlationid": cmd["correlationid"]}, status=202)
    return criar_compra
# [/livro:cd_bff_replyto_vas]


def rotas(leitura: LeituraDasCompras):
    # [livro:cd_vas_consolida]
    @app.post("/callbacks/compras")                    # a Projection: o replyto dos comandos do VAS
    async def projetar(req):
        r = req.json()                                 # a resposta final da SAGA traz os dados do fluxo
        await leitura.gravar(r["data"]["compraId"], r["type"], r["data"])
        await publicar("notificacoes-ui.inbound", comando(   # avisa a interface de que o resultado chegou
            "Notificar", {"compraId": r["data"]["compraId"], "situacao": r["type"]},
            r["correlationid"], "meus-ingressos-vas"))
        return resposta(204)

    @app.get("/compras/{id}")                          # a base de consulta dos BFFs
    async def compra(req):
        return json(await leitura.buscar(req.params["id"]) or {}, status=200)
    # [/livro:cd_vas_consolida]
    return projetar, compra

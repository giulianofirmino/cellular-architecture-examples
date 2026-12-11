"""Saídas do BFF em Event-Driven: o modelo de leitura no MongoDB e a Compra de Ingressos por HTTP."""
from __future__ import annotations

import os

from comum.web import http

COMPRA_DE_INGRESSOS = os.environ.get("COMPRA_DE_INGRESSOS", "http://compra-ingressos.nossocinema.internal")


class LeituraMongo:
    def __init__(self, visao_bff):
        self.visao = visao_bff

    async def gravar(self, compra_id, situacao, atualizado_em):
        await self.visao.update_one({"_id": compra_id},
                                    {"$set": {"situacao": situacao, "atualizadoEm": atualizado_em}}, upsert=True)

    async def compra(self, compra_id):
        return await self.visao.find_one({"_id": compra_id})


class CompraIngressosHttp:
    async def criar(self, pedido):
        return (await http.post(f"{COMPRA_DE_INGRESSOS}/compras", json=pedido, timeout=1.0)).json()

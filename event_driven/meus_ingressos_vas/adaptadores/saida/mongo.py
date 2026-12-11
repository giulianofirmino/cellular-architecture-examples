"""Saída do VAS Meus Ingressos: o agregado por cliente no MongoDB do próprio VAS."""
from __future__ import annotations


class ComprasDoClienteMongo:
    def __init__(self, meus_ingressos):
        self.c = meus_ingressos

    # [livro:novo_vas]
    async def adicionar_compra(self, cliente_id, compra_id, sessao_id):
        await self.c.update_one({"_id": cliente_id, "compras.compraId": {"$ne": compra_id}},   # idempotente
                                {"$push": {"compras": {"compraId": compra_id, "sessaoId": sessao_id, "ingressos": []}}},
                                upsert=True)

    async def adicionar_ingressos(self, compra_id, ingressos):
        await self.c.update_one({"compras.compraId": compra_id}, {"$set": {"compras.$.ingressos": ingressos}})
    # [/livro:novo_vas]

    async def do_cliente(self, cliente_id):
        return await self.c.find_one({"_id": cliente_id}) or {"compras": []}

"""A visão do Meus Ingressos no MongoDB: um documento por compra, no banco exclusivo do VAS."""
from __future__ import annotations

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:                                    # pip install pymongo
    DuplicateKeyError = Exception

from datetime import datetime, timezone

from ..modelo.visao import PRESENTES, resumo


class VisaoMongo:
    def __init__(self, db):
        self.db = db

    # [livro:sd_compor]
    async def compor(self, compra_id, parte, campos, versao):
        try:
            await self.db.compras.update_one(
                {"_id": compra_id, f"versao.{parte}": {"$not": {"$gte": versao}}},   # sinal atrasado não regride
                {"$set": {parte: campos, f"versao.{parte}": versao}},
                upsert=True)
        except DuplicateKeyError:
            pass                                       # a parte já está mais nova que o sinal

    async def enriquecer(self, sessao_id, campos):
        await self.db.compras.update_many({"compra.sessao": sessao_id},      # todas as compras dessa sessão
                                          {"$set": {"sessao": campos}})

    async def marcar_suspeita(self, cpf):
        await self.db.compras.update_many({"compra.cpf": cpf}, {"$set": {"suspeita": True}})   # outra chave: o CPF

    # [/livro:sd_compor]

    # [livro:sd_ler]
    async def resumo(self, compra_id) -> dict | None:
        compra = await self.db.compras.find_one({"_id": compra_id})
        return resumo(compra) if compra else None       # a visão já está composta: uma leitura por chave
    # [/livro:sd_ler]

    # [livro:sd_observar]
    async def completas(self):
        """O banco observa as mudanças: entrega cada compra que acaba de ter todas as partes presentes."""
        async for compra in self.db.compras.find(PRESENTES):                  # o que ficou para trás numa queda
            yield compra
        mudancas = [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]},
                                **{f"fullDocument.{k}": v for k, v in PRESENTES.items()}}}]
        async with self.db.compras.watch(mudancas, full_document="updateLookup") as stream:
            async for m in stream:                                           # só quando as partes estão presentes
                yield m["fullDocument"]

    async def marcar_emitida(self, compra_id):
        await self.db.compras.update_one({"_id": compra_id}, {"$set": {"emitidaEm": datetime.now(timezone.utc)}})
    # [/livro:sd_observar]

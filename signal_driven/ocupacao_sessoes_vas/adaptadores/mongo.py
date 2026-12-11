"""Os sinais e as agregações da Ocupação de Sessões no MongoDB, o banco exclusivo do VAS."""
from __future__ import annotations

from datetime import datetime, timezone

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:                                    # pip install pymongo
    DuplicateKeyError = Exception

from ..modelo.ocupacao import LUGARES, Ocupacao


class SinaisMongo:
    def __init__(self, db):
        self.db = db

    # [livro:sd_guardar]
    async def guardar(self, s, sessao_id):
        try:
            await self.db.sinais.insert_one({"_id": s.id, "sessao": sessao_id, "compra": s.get("compraId"),
                                             "tipo": s.type, "lugares": LUGARES[s.type](s.data)})
        except DuplicateKeyError:
            return                                     # sinal entregue de novo: nada muda, nada a agregar
        await self.agregar(sessao_id)

    async def sessao_da_compra(self, compra_id):
        emitidos = await self.db.sinais.find_one({"tipo": "IngressosEmitidos", "compra": compra_id})
        return emitidos and emitidos["sessao"]
    # [/livro:sd_guardar]

    # [livro:sd_aggregate]
    async def agregar(self, sessao_id):
        """A agregação é do banco: soma os sinais da sessão e grava o resultado na coleção ocupacoes."""
        await self.db.sinais.aggregate([
            {"$match": {"sessao": sessao_id}},                                 # índice: { sessao: 1 }
            {"$group": {"_id": "$sessao",
                        "lugares": {"$sum": "$lugares"},
                        "compras": {"$sum": {"$cond": [{"$eq": ["$tipo", "IngressosEmitidos"]}, 1, 0]}}}},
            {"$set": {"agregadaEm": "$$NOW"}},
            {"$merge": {"into": "ocupacoes", "whenMatched": "merge", "whenNotMatched": "insert"}},
        ]).to_list(None)
    # [/livro:sd_aggregate]

    async def ocupacao(self, sessao_id) -> Ocupacao | None:
        r = await self.db.ocupacoes.find_one({"_id": sessao_id})
        return Ocupacao(r["lugares"], r["compras"]) if r else None

    # [livro:sd_novas_agregacoes]
    async def novas_agregacoes(self):
        """O banco observa as mudanças: entrega cada agregação gravada e ainda não emitida."""
        pendentes = {"$expr": {"$or": [{"$not": ["$emitidaEm"]}, {"$gt": ["$agregadaEm", "$emitidaEm"]}]}}
        async for r in self.db.ocupacoes.find(pendentes):                    # o que ficou para trás numa queda
            yield r
        mudancas = [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]},
                                "updateDescription.updatedFields.emitidaEm": {"$exists": False}}}]
        async with self.db.ocupacoes.watch(mudancas, full_document="updateLookup") as stream:
            async for m in stream:                                           # cada nova agregação, não a marcação
                yield m["fullDocument"]

    async def marcar_emitida(self, sessao_id, agregada_em):
        await self.db.ocupacoes.update_one({"_id": sessao_id}, {"$set": {"emitidaEm": agregada_em}})
    # [/livro:sd_novas_agregacoes]

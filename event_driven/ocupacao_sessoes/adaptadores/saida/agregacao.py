"""Ocupação de Sessões por Event Aggregation: a mesma ocupação, calculada pelo banco sobre os eventos gravados pelo Sink."""
from __future__ import annotations


# [livro:ed_aggregation]
async def agregar_ocupacao(mongo, sessao_id: str) -> None:
    """A agregação é do banco: soma os eventos da sessão gravados pelo Sink e grava o resultado."""
    await mongo.cinema.ingresso_evento.aggregate([
        {"$match": {"sessao_id": sessao_id}},                                   # índice: { sessao_id: 1 }
        {"$group": {"_id": "$sessao_id",
                    "ingressos": {"$sum": {"$cond": [{"$eq": ["$tipo", "IngressoEmitido"]}, 1, -1]}}}},
        {"$set": {"calculadaEm": "$$NOW"}},
        {"$merge": {"into": "ocupacoes", "whenMatched": "merge", "whenNotMatched": "insert"}},
    ]).to_list(None)
# [/livro:ed_aggregation]


# [livro:ed_aggregation_publicar]
async def publicar_ocupacoes(mongo, producer):
    """O banco avisa cada nova agregação gravada, e o evento complexo é publicado no Kafka."""
    mudancas = [{"$match": {"operationType": {"$in": ["insert", "update"]},
                            "updateDescription.updatedFields.publicadaEm": {"$exists": False}}}]
    async with mongo.cinema.ocupacoes.watch(mudancas, full_document="updateLookup") as stream:
        async for m in stream:
            o = m["fullDocument"]
            await producer.send_and_wait("ocupacao-sessoes.outbound", key=o["_id"].encode(),
                                         value={"sessaoId": o["_id"], "ingressos": o["ingressos"]})
            await mongo.cinema.ocupacoes.update_one({"_id": o["_id"]}, {"$set": {"publicadaEm": o["calculadaEm"]}})
# [/livro:ed_aggregation_publicar]

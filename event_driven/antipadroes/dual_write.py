"""Antipadrão: Dual Write. As soluções são Outbox, CDC e Event Sourcing (compra_ingressos/adaptadores/saida)."""


async def salvar_banco_primeiro(db, producer, id, sessao_id):
    # [livro:67]
    await db.execute("INSERT INTO compra (id, sessao_id, status) VALUES ($1, $2, $3)", id, sessao_id, "CRIADA")
    # se a aplicação cair aqui, a compra existe e o evento nunca é publicado
    await producer.send_and_wait("compra-ingressos.outbound", key=id,
                                 value={"type": "CompraCriada", "compraId": id, "sessaoId": sessao_id})
    # [/livro:67]


async def salvar_evento_primeiro(db, producer, id, sessao_id):
    # [livro:68]
    await producer.send_and_wait("compra-ingressos.outbound", key=id,
                                 value={"type": "CompraCriada", "compraId": id, "sessaoId": sessao_id})
    # se a aplicação cair aqui, ou o INSERT falhar (por exemplo, assento já vendido),
    # o evento já foi publicado para uma compra que nunca existiu
    await db.execute("INSERT INTO compra (id, sessao_id, status) VALUES ($1, $2, $3)", id, sessao_id, "CRIADA")
    # [/livro:68]

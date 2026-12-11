"""CDC do agregado no MongoDB: um Change Stream na coleção de compras, publicado como evento de negócio."""
from __future__ import annotations

import json

from comum.kafka import producer
from comum.pendente import pendente

tokens = pendente("tokens", "onde o leitor guarda o último resume token: obter e guardar")
SOURCE, TOPICO = "compra-ingressos-msrv", "compra-ingressos.outbound"
TIPOS = {("CRIADA", None): "CompraCriada", ("CONFIRMADA", "CRIADA"): "CompraConfirmada", ("CANCELADA", "CONFIRMADA"): "CompraCancelada"}


# [livro:cdc_change_streams]
async def ler(compras) -> None:                              # compras: a coleção, no Motor (PyMongo assíncrono)
    async with compras.watch(
            [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]}}}],
            full_document="updateLookup",                    # o documento inteiro depois da mudança
            full_document_before_change="whenAvailable",     # e antes dela (pré-imagens, MongoDB 6.0+)
            resume_after=await tokens.obter()) as stream:    # depois de uma queda, continua de onde parou
        async for mudanca in stream:
            depois, antes = mudanca["fullDocument"], mudanca.get("fullDocumentBeforeChange") or {}
            tipo = TIPOS.get((depois["status"], antes.get("status")))
            if tipo:
                evento = {"specversion": "1.0", "kind": "event", "type": tipo,
                          "id": mudanca["_id"]["_data"],      # o resume token identifica a mudança
                          "source": SOURCE, "time": mudanca["wallTime"].isoformat(),
                          "correlationid": depois["correlationId"], "datacontenttype": "application/json",
                          "data": {"compraId": depois["_id"], **{k: v for k, v in depois.items() if k != "_id"}}}
                await producer.send_and_wait(TOPICO, key=depois["_id"], value=json.dumps(evento, default=str))
            await tokens.guardar(stream.resume_token)        # só depois de publicar
# [/livro:cdc_change_streams]

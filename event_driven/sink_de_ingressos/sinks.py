"""Sinks de ingressos (Data Writing Patterns): aplicações técnicas, só adaptadores.

Não há regra de negócio: o Sink lê o canal e grava no destino, de forma idempotente.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid5

from comum.eventstore import StreamState, novo_evento
from comum.kafka import consumidor

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:                                    # pip install pymongo
    DuplicateKeyError = Exception

NAMESPACE = UUID("6f1c2a3e-2b7d-4c1a-9e55-3f0a8d1b2c44")      # namespace fixo da aplicação


# [livro:96]
async def sink_com_event_store(eventstore):
    async for msg in consumidor("ocupacao-sessoes.inbound", grupo="sink-ingressos-store", desde_o_inicio=True, avro=True):
        ingresso_id = int.from_bytes(msg.key, "big")
        evento = msg.value
        await eventstore.append_to_stream(f"ingresso-{ingresso_id}", current_version=StreamState.ANY,
            events=novo_evento(evento["tipo"], evento,
                               # o mesmo offset gera sempre o mesmo id: reentregas não duplicam o evento
                               id=uuid5(NAMESPACE, f"{msg.topic}-{msg.partition}-{msg.offset}")))
# [/livro:96]


# [livro:97]
async def sink_com_database(mongo):
    eventos = mongo.cinema.ingresso_evento
    async for msg in consumidor("ocupacao-sessoes.inbound", grupo="sink-ingressos", desde_o_inicio=True, avro=True):
        evento = msg.value                                         # valor em Avro, já decodificado
        await eventos.replace_one(
            {"_id": f"{msg.topic}-{msg.partition}-{msg.offset}"},    # posição no tópico
            {"ingressoId": int.from_bytes(msg.key, "big"),          # chave INT no formato KAFKA
             **evento, "recebidoEm": datetime.now(timezone.utc)},
            upsert=True)
# [/livro:97]


# [livro:novo_escritor_unico]
CAMPOS = {"CompraConfirmada": ("compra", ["clienteId", "sessaoId", "assentos"]),
          "IngressosEmitidos": ("emissao", ["ingressos"])}


async def escritor_unico(visao_ingressos):
    # um único inbound, alimentado pelo Merge das duas fontes e particionado pela compra
    async for msg in consumidor(["visao-ingressos.inbound"], grupo="sink-visao-ingressos"):
        e = msg.value
        if e["type"] not in CAMPOS:
            continue
        fonte, campos = CAMPOS[e["type"]]
        d, versao = e["data"], msg.offset
        try:
            await visao_ingressos.update_one(
                {"_id": d["compraId"], f"versao.{fonte}": {"$not": {"$gte": versao}}},   # só avança
                {"$set": {**{c: d[c] for c in campos}, f"versao.{fonte}": versao}},
                upsert=True)
        except DuplicateKeyError:
            pass                                         # versão antiga: o documento já está à frente
# [/livro:novo_escritor_unico]

"""Porta Eventos da Compra de Ingressos em Message-Driven: o `.outbound` com Avro e Schema Registry.

O caso de uso publica um evento do domínio; o adaptador escolhe o schema pelo tipo, registra-o
com a estratégia de subject escolhida (recusando o que for incompatível) e serializa.
"""
from __future__ import annotations

from comum.eventos import chave, envelope
from comum.kafka import producer
from comum.web import json_dumps

try:
    from confluent_kafka.schema_registry import Schema, SchemaRegistryClient
except ImportError:                                    # pip install confluent-kafka fastavro
    Schema = SchemaRegistryClient = None

# [livro:142]
COMPRA_CRIADA = {
    "type": "record", "name": "CompraCriada", "namespace": "cinema.compra",
    "fields": [
        {"name": "compraId", "type": "string"},
        {"name": "clienteId", "type": "string"},
        {"name": "sessaoId", "type": "string"},
    ],
}
SCHEMAS = {"CompraCriada": COMPRA_CRIADA}                        # um schema por tipo de evento

# o que muda de uma estratégia para outra é só o nome do subject
ESTRATEGIAS = {
    "topic":        lambda topico, schema: f"{topico}-value",
    "record":       lambda topico, schema: f"{schema['namespace']}.{schema['name']}",
    "topic_record": lambda topico, schema: f"{topico}-{schema['namespace']}.{schema['name']}",
}


class EventosEmAvro:
    # [omitir]
    def __init__(self, registry, topico="compra-ingressos.outbound", estrategia="topic_record",
                 source="compra-ingressos-msrv"):
        self.registry, self.topico, self.estrategia, self.source = registry, topico, estrategia, source

    # [/omitir]
    async def publicar(self, evento, correlacao=None):
        schema = SCHEMAS[evento.tipo]
        subject = ESTRATEGIAS[self.estrategia](self.topico, schema)
        schema_id = self.registry.register_schema(subject, Schema(json_dumps(schema), "AVRO"))   # recusa se incompatível
        await producer.send_and_wait(self.topico, key=chave(evento),
                                     value=codificar_avro(schema_id, schema, envelope(evento, self.source, correlacao)["data"]))
# [/livro:142]


def codificar_avro(schema_id: int, schema: dict, valor: dict) -> bytes:
    """Formato do Schema Registry: byte mágico 0, id do schema (4 bytes) e o Avro (fastavro)."""
    import io
    import struct

    from fastavro import parse_schema, schemaless_writer
    corpo = io.BytesIO()
    schemaless_writer(corpo, parse_schema(schema), valor)
    return b"\x00" + struct.pack(">I", schema_id) + corpo.getvalue()

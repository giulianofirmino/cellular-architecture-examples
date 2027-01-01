from __future__ import annotations

from common.events import key, envelope
from common.kafka import producer
from common.web import json_dumps

try:
    from confluent_kafka.schema_registry import Schema, SchemaRegistryClient
except ImportError:
    Schema = SchemaRegistryClient = None

# [book:142]
PURCHASE_CREATED = {
    "type": "record", "name": "PurchaseCreated", "namespace": "cinema.purchase",
    "fields": [
        {"name": "purchaseId", "type": "string"},
        {"name": "customerId", "type": "string"},
        {"name": "showtimeId", "type": "string"},
    ],
}
SCHEMAS = {"PurchaseCreated": PURCHASE_CREATED}

STRATEGIES = {
    "topic":        lambda topic, schema: f"{topic}-value",
    "record":       lambda topic, schema: f"{schema['namespace']}.{schema['name']}",
    "topic_record": lambda topic, schema: f"{topic}-{schema['namespace']}.{schema['name']}",
}


class EventsAtAvro:
    # [omit]
    def __init__(self, registry, topic="ticket-purchase.outbound", strategy="topic_record",
                 source="ticket-purchase-msrv"):
        self.registry, self.topic, self.strategy, self.source = registry, topic, strategy, source

    # [/omit]
    async def publish(self, event, correlation=None):
        schema = SCHEMAS[event.type]
        subject = STRATEGIES[self.strategy](self.topic, schema)
        schema_id = self.registry.register_schema(subject, Schema(json_dumps(schema), "AVRO"))
        await producer.send_and_wait(self.topic, key=key(event),
                                     value=encode_avro(schema_id, schema, envelope(event, self.source, correlation)["data"]))
# [/book:142]


def encode_avro(schema_id: int, schema: dict, amount: dict) -> bytes:
    import io
    import struct

    from fastavro import parse_schema, schemaless_writer
    body = io.BytesIO()
    schemaless_writer(body, parse_schema(schema), amount)
    return b"\x00" + struct.pack(">I", schema_id) + body.getvalue()

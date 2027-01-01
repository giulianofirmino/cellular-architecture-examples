from __future__ import annotations

import json as _json
import os

try:
    from aiokafka import AIOKafkaConsumer, AIOKafkaProducer, ConsumerRebalanceListener, TopicPartition  # noqa: F401
    from aiokafka.admin import AIOKafkaAdminClient, NewTopic  # noqa: F401
    _INSTALLED = True
except ImportError:
    from common.pending import pending
    AIOKafkaConsumer = AIOKafkaProducer = AIOKafkaAdminClient = pending("aiokafka", "pip install aiokafka")
    TopicPartition = NewTopic = pending("aiokafka", "pip install aiokafka")

    class ConsumerRebalanceListener:  # noqa: D101
        ...
    _INSTALLED = False

try:
    from confluent_kafka import AcknowledgeType, ShareConsumer  # noqa: F401
except ImportError:
    from common.pending import pending
    AcknowledgeType = pending("AcknowledgeType", 'pip install "confluent-kafka>=2.15"')
    ShareConsumer = pending("ShareConsumer", 'pip install "confluent-kafka>=2.15"')

KAFKA = {"bootstrap_servers": os.environ.get("KAFKA", "kafka:9092")}


def _json_bytes(v):
    return v if isinstance(v, (bytes, bytearray)) else _json.dumps(v).encode()


if _INSTALLED:
    producer = AIOKafkaProducer(key_serializer=lambda k: k if isinstance(k, bytes) else str(k).encode(),
                                value_serializer=_json_bytes, **KAFKA)
    admin = AIOKafkaAdminClient(**KAFKA)
else:
    producer = pending("producer", "pip install aiokafka")
    admin = pending("admin", "pip install aiokafka")


def consumer(topic: "str | list[str]", group: str, since_start: bool = False, auto_commit: bool = True,
               avro: bool = False) -> AIOKafkaConsumer:
    """Consumer of a topic in a group; `async for msg in consumer(...)` delivers `msg.value` already decoded."""
    decode = decode_avro if avro else (lambda v: _json.loads(v))
    topics = [topic] if isinstance(topic, str) else topic
    return AIOKafkaConsumer(*topics, group_id=group, enable_auto_commit=auto_commit,
                            auto_offset_reset="earliest" if since_start else "latest",
                            value_deserializer=decode, **KAFKA)


def shared_consumer(topic: str, group: str) -> ShareConsumer:
    c = ShareConsumer({"bootstrap.servers": KAFKA["bootstrap_servers"], "group.id": group,
                       "share.acknowledgement.mode": "explicit"})
    c.subscribe([topic])
    return c


def decode_avro(amount: bytes):
    raise NotImplementedError("Schema Registry: to be implemented")

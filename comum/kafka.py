"""Kafka com aiokafka: produtor e consumidores com JSON (ou Avro) já serializado."""
from __future__ import annotations

import json as _json
import os

try:                                                   # pip install aiokafka
    from aiokafka import AIOKafkaConsumer, AIOKafkaProducer, ConsumerRebalanceListener, TopicPartition  # noqa: F401
    from aiokafka.admin import AIOKafkaAdminClient, NewTopic  # noqa: F401
    _INSTALADO = True
except ImportError:
    from comum.pendente import pendente
    AIOKafkaConsumer = AIOKafkaProducer = AIOKafkaAdminClient = pendente("aiokafka", "pip install aiokafka")
    TopicPartition = NewTopic = pendente("aiokafka", "pip install aiokafka")

    class ConsumerRebalanceListener:  # noqa: D101
        ...
    _INSTALADO = False

try:                                                   # pip install "confluent-kafka>=2.15" (share groups, Kafka 4.2+)
    from confluent_kafka import AcknowledgeType, ShareConsumer  # noqa: F401
except ImportError:
    from comum.pendente import pendente
    AcknowledgeType = pendente("AcknowledgeType", 'pip install "confluent-kafka>=2.15"')
    ShareConsumer = pendente("ShareConsumer", 'pip install "confluent-kafka>=2.15"')

KAFKA = {"bootstrap_servers": os.environ.get("KAFKA", "kafka:9092")}


def _json_bytes(v):
    return v if isinstance(v, (bytes, bytearray)) else _json.dumps(v).encode()


if _INSTALADO:
    producer = AIOKafkaProducer(key_serializer=lambda k: k if isinstance(k, bytes) else str(k).encode(),
                                value_serializer=_json_bytes, **KAFKA)
    admin = AIOKafkaAdminClient(**KAFKA)
else:
    producer = pendente("producer", "pip install aiokafka")
    admin = pendente("admin", "pip install aiokafka")


def consumidor(topico: "str | list[str]", grupo: str, desde_o_inicio: bool = False, auto_commit: bool = True,
               avro: bool = False) -> AIOKafkaConsumer:
    """Consumidor de um tópico num grupo; `async for msg in consumidor(...)` entrega `msg.value` já decodificado."""
    decodificar = decodificar_avro if avro else (lambda v: _json.loads(v))
    topicos = [topico] if isinstance(topico, str) else topico
    return AIOKafkaConsumer(*topicos, group_id=grupo, enable_auto_commit=auto_commit,
                            auto_offset_reset="earliest" if desde_o_inicio else "latest",
                            value_deserializer=decodificar, **KAFKA)


def consumidor_compartilhado(topico: str, grupo: str) -> ShareConsumer:
    """Consumidor de um share group (Queues for Kafka): as instâncias dividem os registros, até de uma mesma partição."""
    c = ShareConsumer({"bootstrap.servers": KAFKA["bootstrap_servers"], "group.id": grupo,
                       "share.acknowledgement.mode": "explicit"})    # cada registro é confirmado pela aplicação
    c.subscribe([topico])
    return c


def decodificar_avro(valor: bytes):
    """Decodifica Avro pelo Schema Registry (confluent-kafka); configurado na implementação."""
    raise NotImplementedError("Schema Registry: a implementar")

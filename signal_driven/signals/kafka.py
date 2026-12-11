"""Barramento e caixa de entrada sobre Kafka."""
import logging
import os
import time

from kafka import KafkaConsumer, KafkaProducer

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.kafka")
SERVIDORES = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")


class KafkaBus:
    def __init__(self, ingress: dict):
        self.topico = ingress["topic"]                                  # ex.: sdf.signals, informado pelo registry
        self.producer = KafkaProducer(bootstrap_servers=SERVIDORES, acks="all", retries=5)

    def publish(self, envelope: Signal) -> None:
        chave = envelope.key or envelope.id                    # mesma entidade, mesma partição
        self.producer.send(self.topico, para_json(envelope).encode(), key=chave.encode()).get(timeout=20)


class KafkaInbox:
    def __init__(self, binding: dict):
        self.topico, self.grupo = binding["topic"], binding["group"]    # tópico exclusivo da aplicação

    def receive(self, entregar, ativo) -> None:
        while True:
            try:
                consumer = KafkaConsumer(self.topico, bootstrap_servers=SERVIDORES, group_id=self.grupo,
                                         enable_auto_commit=False, auto_offset_reset="earliest")
                try:
                    while True:
                        lotes = consumer.poll(timeout_ms=1500, max_records=50)
                        ativo()
                        for registros in lotes.values():
                            for r in registros:
                                entregar(de_json(r.value))
                                consumer.commit()                       # confirma depois de tratar
                finally:
                    consumer.close()
            except Exception as exc:                                    # falha no tratamento: relê do último commit
                log.warning("Reconectando à caixa de entrada: %s", exc)
                time.sleep(3)

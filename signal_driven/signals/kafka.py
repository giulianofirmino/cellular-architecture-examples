import logging
import os
import time

from kafka import KafkaConsumer, KafkaProducer

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.kafka")
SERVERS = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")


class KafkaBus:
    def __init__(self, ingress: dict):
        self.topic = ingress["topic"]
        self.producer = KafkaProducer(bootstrap_servers=SERVERS, acks="all", retries=5)

    def publish(self, envelope: Signal) -> None:
        key = envelope.key or envelope.id
        self.producer.send(self.topic, para_json(envelope).encode(), key=key.encode()).get(timeout=20)


class KafkaInbox:
    def __init__(self, binding: dict):
        self.topic, self.group = binding["topic"], binding["group"]

    def receive(self, deliver, active) -> None:
        while True:
            try:
                consumer = KafkaConsumer(self.topic, bootstrap_servers=SERVERS, group_id=self.group,
                                         enable_auto_commit=False, auto_offset_reset="earliest")
                try:
                    while True:
                        batches = consumer.poll(timeout_ms=1500, max_records=50)
                        active()
                        for records in batches.values():
                            for r in records:
                                deliver(de_json(r.value))
                                consumer.commit()
                finally:
                    consumer.close()
            except Exception as exc:
                log.warning("Reconnecting to the inbox: %s", exc)
                time.sleep(3)

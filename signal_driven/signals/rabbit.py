import logging
import os
import time

import pika
import requests

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.rabbit")
URL = os.getenv("RABBIT_URL", "amqp://sdf:sdfpass@rabbitmq:5672/%2F")
REGISTRY = os.getenv("SIGNAL_REGISTRY", "http://registry:8000")
PERSISTENT = pika.BasicProperties(delivery_mode=2, content_type="application/json")


class _Publisher:
    def __init__(self):
        self.connection = self.channel = None

    def open_channel(self):
        if self.connection is None or self.connection.is_closed:
            self.connection = pika.BlockingConnection(pika.URLParameters(URL))
            self.channel = self.connection.channel()
            self.channel.confirm_delivery()
        return self.channel


class RabbitStreamBus(_Publisher):
    def __init__(self, ingress: dict):
        super().__init__()
        self.stream = ingress["queue"]

    def publish(self, envelope: Signal) -> None:
        self.open_channel().basic_publish(exchange="", routing_key=self.stream,
                                          body=para_json(envelope).encode(), properties=PERSISTENT)


class RabbitTopicBus(_Publisher):
    def __init__(self, ingress: dict):
        super().__init__()
        self.exchange = ingress["exchange"]

    def publish(self, envelope: Signal) -> None:
        self.open_channel().basic_publish(exchange=self.exchange, routing_key=envelope.type,
                                          body=para_json(envelope).encode(), properties=PERSISTENT)


class RabbitInbox:
    def __init__(self, binding: dict):
        self.queue = binding["queue"]

    def receive(self, deliver, active) -> None:
        while True:
            try:
                connection = pika.BlockingConnection(pika.URLParameters(URL))
                channel = connection.channel()
                channel.basic_qos(prefetch_count=5)
                def on_receive(ch, method, props, body):
                    active()
                    try:
                        deliver(de_json(body))
                        ch.basic_ack(method.delivery_tag)
                    except Exception as exc:
                        log.warning("Handler failed, signal returned to the queue: %s", exc)
                        ch.basic_nack(method.delivery_tag, requeue=True)
                channel.basic_consume(queue=self.queue, on_message_callback=on_receive)
                while True:
                    connection.process_data_events(time_limit=2)
                    active()
            except Exception as exc:
                log.warning("Reconnecting to the inbox: %s", exc)
                time.sleep(3)


class RabbitStreamInbox:
    def __init__(self, binding: dict):
        self.stream, self.position = binding["queue"], REGISTRY + binding["offsets"]

    def receive(self, deliver, active) -> None:
        while True:
            try:
                start = requests.get(self.position, timeout=8).json()["offset"]
                connection = pika.BlockingConnection(pika.URLParameters(URL))
                channel = connection.channel()
                channel.basic_qos(prefetch_count=20)
                def on_receive(ch, method, props, body):
                    active()
                    deliver(de_json(body))
                    ch.basic_ack(method.delivery_tag)
                    requests.put(self.position, json={"offset": props.headers["x-stream-offset"] + 1},
                                 timeout=8).raise_for_status()
                channel.basic_consume(queue=self.stream, on_message_callback=on_receive,
                                    arguments={"x-stream-offset": start if start is not None else "first"})
                while True:
                    connection.process_data_events(time_limit=2)
                    active()
            except Exception as exc:
                log.warning("Reconnecting to the inbox: %s", exc)
                time.sleep(3)

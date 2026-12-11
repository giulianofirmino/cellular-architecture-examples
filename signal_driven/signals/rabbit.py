"""Barramento e caixas de entrada sobre RabbitMQ: stream, topic e queue."""
import logging
import os
import time

import pika
import requests

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.rabbit")
URL = os.getenv("RABBIT_URL", "amqp://sdf:sdfpass@rabbitmq:5672/%2F")
REGISTRY = os.getenv("SIGNAL_REGISTRY", "http://registry:8000")
PERSISTENTE = pika.BasicProperties(delivery_mode=2, content_type="application/json")


class _Publicador:
    """Mantém uma conexão com confirmação de entrega e a refaz se cair."""
    def __init__(self):
        self.conexao = self.canal = None

    def canal_aberto(self):
        if self.conexao is None or self.conexao.is_closed:
            self.conexao = pika.BlockingConnection(pika.URLParameters(URL))
            self.canal = self.conexao.channel()
            self.canal.confirm_delivery()
        return self.canal


class RabbitStreamBus(_Publicador):
    def __init__(self, ingress: dict):
        super().__init__()
        self.stream = ingress["queue"]                                  # stream único, informado pelo registry

    def publish(self, envelope: Signal) -> None:
        self.canal_aberto().basic_publish(exchange="", routing_key=self.stream,
                                          body=para_json(envelope).encode(), properties=PERSISTENTE)


class RabbitTopicBus(_Publicador):
    def __init__(self, ingress: dict):
        super().__init__()
        self.exchange = ingress["exchange"]                             # topic exchange única

    def publish(self, envelope: Signal) -> None:
        # a routing key é o tipo do sinal: os Subscribers podem filtrar no próprio broker
        self.canal_aberto().basic_publish(exchange=self.exchange, routing_key=envelope.type,
                                          body=para_json(envelope).encode(), properties=PERSISTENTE)


class RabbitInbox:
    """Queue exclusiva da aplicação, compartilhada pelas réplicas."""
    def __init__(self, binding: dict):
        self.fila = binding["queue"]

    def receive(self, entregar, ativo) -> None:
        while True:
            try:
                conexao = pika.BlockingConnection(pika.URLParameters(URL))
                canal = conexao.channel()
                canal.basic_qos(prefetch_count=5)
                def ao_receber(ch, method, props, body):
                    ativo()
                    try:
                        entregar(de_json(body))
                        ch.basic_ack(method.delivery_tag)               # confirma depois de tratar
                    except Exception as exc:
                        log.warning("Tratamento falhou, sinal devolvido à fila: %s", exc)
                        ch.basic_nack(method.delivery_tag, requeue=True)
                canal.basic_consume(queue=self.fila, on_message_callback=ao_receber)
                while True:
                    conexao.process_data_events(time_limit=2)
                    ativo()
            except Exception as exc:
                log.warning("Reconectando à caixa de entrada: %s", exc)
                time.sleep(3)


class RabbitStreamInbox:
    """Stream exclusivo da aplicação. A leitura não remove os sinais: a posição fica no registry.
    Com AMQP, cada consumidor lê o stream inteiro; por isso, use uma réplica por aplicação."""
    def __init__(self, binding: dict):
        self.stream, self.posicao = binding["queue"], REGISTRY + binding["offsets"]

    def receive(self, entregar, ativo) -> None:
        while True:
            try:
                inicio = requests.get(self.posicao, timeout=8).json()["offset"]
                conexao = pika.BlockingConnection(pika.URLParameters(URL))
                canal = conexao.channel()
                canal.basic_qos(prefetch_count=20)                      # obrigatório para consumir streams
                def ao_receber(ch, method, props, body):
                    ativo()
                    entregar(de_json(body))                             # se falhar, relê da última posição gravada
                    ch.basic_ack(method.delivery_tag)
                    requests.put(self.posicao, json={"offset": props.headers["x-stream-offset"] + 1},
                                 timeout=8).raise_for_status()          # confirma depois de tratar
                canal.basic_consume(queue=self.stream, on_message_callback=ao_receber,
                                    arguments={"x-stream-offset": inicio if inicio is not None else "first"})
                while True:
                    conexao.process_data_events(time_limit=2)
                    ativo()
            except Exception as exc:
                log.warning("Reconectando à caixa de entrada: %s", exc)
                time.sleep(3)

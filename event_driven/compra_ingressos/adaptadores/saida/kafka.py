"""Saída da Compra de Ingressos para o Kafka: o tópico de saída e a publicação dos eventos.

Os casos de uso publicam pela porta Eventos; EventosNoKafka (comum/eventos.py) monta o envelope
CloudEvents e usa o identificador da compra como chave.
"""
from __future__ import annotations

from comum.eventos import EventosNoKafka, envelope
from comum.kafka import NewTopic, admin, producer

SOURCE = "compra-ingressos-msrv"


async def criar_topico() -> None:
    # [livro:62]
    # [livro:106]
    await admin.create_topics([NewTopic("compra-ingressos.outbound", num_partitions=4, replication_factor=3)])
    # [so:62]
    # até 4 consumidores por grupo; a chave escolhe a partição: partição = hash(compraId) % 4
    # [/so]
    # [/livro:106]
    # [/livro:62]


def eventos_da_compra() -> EventosNoKafka:
    """A porta Eventos da Compra de Ingressos: retenção limitada, por exemplo 7 dias."""
    return EventosNoKafka(producer, "compra-ingressos.outbound", SOURCE)


async def publicar_e_ver_a_particao(evento, correlacao=None):
    # [livro:107]
    gravacao = await producer.send_and_wait("compra-ingressos.outbound", key=evento.compra_id,
                                            value=envelope(evento, SOURCE, correlacao))
    # gravacao = RecordMetadata(topic='compra-ingressos.outbound', partition=1, offset=1522, ...)
    # [/livro:107]
    return gravacao

"""A Emissão de Ingressos num super stream do RabbitMQ: o nome do consumidor faz o papel do grupo."""
from __future__ import annotations

import json

from comum.rabbitmq_stream import (RABBIT, AMQPMessage, ConsumerOffsetSpecification, EventContext, MessageContext,
                                   OffsetNotFound, OffsetSpecification, OffsetType, SuperStreamConsumer, amqp_decoder)

from nosso_cinema.emissao_ingressos.aplicacao.coreografia import GuardarReserva

GRUPO = "emissao-ingressos"


class SuperStreamDeCompras:
    def __init__(self, guardar: GuardarReserva):
        self.guardar = guardar

    # [livro:super_stream_grupo]
    async def executar(self):
        consumidor = SuperStreamConsumer(**RABBIT, super_stream="compra-ingressos.outbound")
        await consumidor.start()
        await consumidor.subscribe(
            callback=self.receber, decoder=amqp_decoder, subscriber_name=GRUPO,
            properties={"single-active-consumer": "true", "name": GRUPO,       # o nome é o grupo
                        "super-stream": "compra-ingressos.outbound"},
            consumer_update_listener=self.assumir,                             # ao assumir uma partição
            offset_specification=ConsumerOffsetSpecification(offset_type=OffsetType.FIRST))
        await consumidor.run()

    async def assumir(self, ativo: bool, contexto: EventContext) -> OffsetSpecification:
        try:                                                                   # continua de onde o grupo parou
            ultimo = await contexto.consumer.query_offset(stream=contexto.stream, subscriber_name=GRUPO)
            return OffsetSpecification(OffsetType.OFFSET, ultimo + 1)
        except OffsetNotFound:
            return OffsetSpecification(OffsetType.FIRST, None)                 # a primeira vez do grupo

    async def receber(self, msg: AMQPMessage, contexto: MessageContext):
        e = json.loads(msg.body)
        if e["type"] == "CompraCriada":
            await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
        await contexto.consumer.store_offset(stream=contexto.stream, offset=contexto.offset,
                                             subscriber_name=GRUPO)             # guarda a posição no servidor
    # [/livro:super_stream_grupo]

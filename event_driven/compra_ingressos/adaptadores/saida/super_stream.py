"""A publicação da Compra de Ingressos num super stream do RabbitMQ: a chave escolhe a partição."""
from __future__ import annotations

import json

from comum.rabbitmq_stream import RABBIT, AMQPMessage, RouteType, SuperStreamProducer


class EventosNoSuperStream:
    """O super stream compra-ingressos.outbound é criado com 4 partições: compra-ingressos.outbound-0 a compra-ingressos.outbound-3."""

    # [livro:super_stream_publicar]
    async def iniciar(self):
        self.producer = SuperStreamProducer(**RABBIT, super_stream="compra-ingressos.outbound",
                                            routing=RouteType.Hash,              # hash da chave, como no Kafka
                                            routing_extractor=self.chave)
        await self.producer.start()

    @staticmethod
    async def chave(mensagem: AMQPMessage) -> str:
        return mensagem.application_properties["compraId"]                     # mesma compra, mesma partição

    async def publicar(self, evento: dict) -> None:
        await self.producer.send(AMQPMessage(body=json.dumps(evento).encode(),
                                             application_properties={"compraId": evento["data"]["compraId"]}))
    # [/livro:super_stream_publicar]

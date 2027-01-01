from __future__ import annotations

import json

from common.rabbitmq_stream import RABBIT, AMQPMessage, RouteType, SuperStreamProducer


class EventsInSuperStream:
    # [book:super_stream_publish]
    async def start(self):
        self.producer = SuperStreamProducer(**RABBIT, super_stream="ticket-purchase.outbound",
                                            routing=RouteType.Hash,
                                            routing_extractor=self.key)
        await self.producer.start()

    @staticmethod
    async def key(message: AMQPMessage) -> str:
        return message.application_properties["purchaseId"]

    async def publish(self, event: dict) -> None:
        await self.producer.send(AMQPMessage(body=json.dumps(event).encode(),
                                             application_properties={"purchaseId": event["data"]["purchaseId"]}))
    # [/book:super_stream_publish]

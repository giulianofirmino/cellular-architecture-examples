from __future__ import annotations

import json

from common.rabbitmq_stream import (RABBIT, AMQPMessage, ConsumerOffsetSpecification, EventContext, MessageContext,
                                   OffsetNotFound, OffsetSpecification, OffsetType, SuperStreamConsumer, amqp_decoder)

from our_cinema.ticket_issuance.application.choreography import StoreReservation

GROUP = "ticket-issuance"


class SuperPurchaseStream:
    def __init__(self, store: StoreReservation):
        self.store = store

    # [book:super_group_stream]
    async def execute(self):
        consumer = SuperStreamConsumer(**RABBIT, super_stream="ticket-purchase.outbound")
        await consumer.start()
        await consumer.subscribe(
            callback=self.receive, decoder=amqp_decoder, subscriber_name=GROUP,
            properties={"single-active-consumer": "true", "name": GROUP,
                        "super-stream": "ticket-purchase.outbound"},
            consumer_update_listener=self.assume,
            offset_specification=ConsumerOffsetSpecification(offset_type=OffsetType.FIRST))
        await consumer.run()

    async def assume(self, active: bool, context: EventContext) -> OffsetSpecification:
        try:
            last = await context.consumer.query_offset(stream=context.stream, subscriber_name=GROUP)
            return OffsetSpecification(OffsetType.OFFSET, last + 1)
        except OffsetNotFound:
            return OffsetSpecification(OffsetType.FIRST, None)

    async def receive(self, msg: AMQPMessage, context: MessageContext):
        e = json.loads(msg.body)
        if e["type"] == "PurchaseCreated":
            await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
        await context.consumer.store_offset(stream=context.stream, offset=context.offset,
                                             subscriber_name=GROUP)
    # [/book:super_group_stream]

from __future__ import annotations

from common.eventstore import payload, stable_hash

from our_cinema.ticket_issuance.application.choreography import StoreReservation


class PersistentSubscription:
    def __init__(self, eventstore, store: StoreReservation):
        self.eventstore, self.store = eventstore, store

    async def create_group(self):
        # [book:65]
        await self.eventstore.create_subscription_to_stream("ticket-issuance", "$ce-purchase",
                                                            resolve_links=True, consumer_strategy="Pinned")
        # [/book:65]

    # [book:65]
    async def execute(self):
        subscription = await self.eventstore.read_subscription_to_stream("ticket-issuance", "$ce-purchase")
        async for event in subscription:
            await self.handle(event)
            await subscription.ack(event)
    # [/book:65]

    async def handle(self, event):
        if event.type == "PurchaseCreated":
            d = payload(event)
            await self.store.execute(d["purchaseId"], d["showtimeId"], d["seats"])


class SubscriptionSplit(PersistentSubscription):
    def __init__(self, eventstore, store: StoreReservation, instance: int, instances: int, checkpoints):
        super().__init__(eventstore, store)
        self.instance, self.instances, self.checkpoints = instance, instances, checkpoints

    # [book:66]
    async def execute(self):
        async for event in await self.eventstore.subscribe_to_all(
                commit_position=await self.checkpoints.read(self.instance),
                filter_include=[r"purchase-.*"], filter_by_stream_name=True):
            if stable_hash(event.stream_name) % self.instances != self.instance:
                continue
            await self.handle(event)
            await self.checkpoints.save(self.instance, event.commit_position)
    # [/book:66]

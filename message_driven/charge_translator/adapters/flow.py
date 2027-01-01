from common.kafka import consumer, producer

from ..model.translation import for_charge


# [book:164]
async def execute():
    async for msg in consumer("purchases_approved", group="charge-translator"):
        await producer.send_and_wait("purchases_for_charge", key=msg.key, value=for_charge(msg.value))
# [/book:164]

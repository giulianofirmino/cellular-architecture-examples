from __future__ import annotations

from common.kafka import consumer

from ...application.compose import Compose


async def execute(compose: Compose):
    # [book:ed_inbound_single]
    async for msg in consumer(["purchase-composer.inbound"], group="purchase-composer"):
        e = msg.value
        await compose.execute(e["type"], e["data"], version=msg.offset)
    # [/book:ed_inbound_single]

from __future__ import annotations

from collections import defaultdict
from typing import Awaitable, Callable

from common.pending import pending

outbox = pending("outbox", "the module's outbox table, written in the use case's transaction")
issue = pending("issue", "IssueTickets use case of the Issuance module")


# [book:mono_events]
class InternalEvents:
    def __init__(self):
        self.handlers: dict[str, list[Callable[[dict], Awaitable[None]]]] = defaultdict(list)

    def on_receive(self, type: str, handler) -> None:
        self.handlers[type].append(handler)

    async def publish(self, event: dict) -> None:
        await outbox.write(event)
        for handler in self.handlers[event["type"]]:
            await handler(event)


events = InternalEvents()
events.on_receive("PurchaseConfirmed", lambda e: issue.execute(e["data"]["purchaseId"]))
# [/book:mono_events]

from __future__ import annotations

import hmac
from datetime import datetime, timezone
from uuid import uuid4

from common.web import json_dumps
from our_cinema.common.model import DomainEvent


class WebhookNotifier:
    def __init__(self, webhooks, deliveries, payments, callback_secret: bytes):
        self.webhooks, self.deliveries, self.payments = webhooks, deliveries, payments
        self.callback_secret = callback_secret

    async def publish(self, event: DomainEvent, correlation: str | None = None) -> None:
        payment = await self.payments.por_id(event.payment_id)
        if payment and payment.callback:
            body = json_dumps({"paymentId": payment.id, "purchaseId": payment.purchase_id,
                                "status": payment.status.value})
            await self._deliver(payment.callback, body, self.callback_secret, correlation)
        await self.notify(event.type, event.kind, event.payload(), correlation)

    # [book:22]
    async def notify(self, event, kind, payload, correlation):
        for w in await self.webhooks.event(event):
            body = json_dumps({
                "specversion": "1.0", "kind": kind, "type": event, "id": str(uuid4()),
                "source": "shopping-cart-msrv", "correlationid": correlation,
                "time": datetime.now(timezone.utc).isoformat(), "datacontenttype": "application/json", "data": payload,
            })
            await self._deliver(w.url, body, w.secret.encode(), correlation)

    async def _deliver(self, url, body, secret: bytes, correlation):
        subscription = hmac.new(secret, body.encode(), "sha256").hexdigest()
        await self.deliveries.schedule(url=url, body=body,
                                    headers={"X-Signature": subscription,
                                             "X-Correlation-Id": correlation})
    # [/book:22]

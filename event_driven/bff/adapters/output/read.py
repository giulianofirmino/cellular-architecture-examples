from __future__ import annotations

import os

from common.web import http

TICKET_PURCHASE = os.environ.get("TICKET_PURCHASE", "http://ticket-purchase.ourcinema.internal")


class ReadMongo:
    def __init__(self, view_bff):
        self.view = view_bff

    async def write(self, purchase_id, status, updated_at):
        await self.view.update_one({"_id": purchase_id},
                                    {"$set": {"status": status, "updatedAt": updated_at}}, upsert=True)

    async def purchase(self, purchase_id):
        return await self.view.find_one({"_id": purchase_id})


class HttpTicketPurchase:
    async def create(self, request):
        return (await http.post(f"{TICKET_PURCHASE}/purchases", json=request, timeout=1.0)).json()

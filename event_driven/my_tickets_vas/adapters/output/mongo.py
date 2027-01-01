from __future__ import annotations


class CustomerPurchasesMongo:
    def __init__(self, my_tickets):
        self.c = my_tickets

    # [book:new_vas]
    async def add_purchase(self, customer_id, purchase_id, showtime_id):
        await self.c.update_one({"_id": customer_id, "purchases.purchaseId": {"$ne": purchase_id}},
                                {"$push": {"purchases": {"purchaseId": purchase_id, "showtimeId": showtime_id, "tickets": []}}},
                                upsert=True)

    async def add_tickets(self, purchase_id, tickets):
        await self.c.update_one({"purchases.purchaseId": purchase_id}, {"$set": {"purchases.$.tickets": tickets}})
    # [/book:new_vas]

    async def customer(self, customer_id):
        return await self.c.find_one({"_id": customer_id}) or {"purchases": []}

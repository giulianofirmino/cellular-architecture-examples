# context: events
from monolithic.internal_events import events


# [book]
async def confirm_purchase_coupled(database, purchase_id: str):
    async with database.transaction() as t:
        await t.execute("UPDATE purchases SET status = 'CONFIRMED' WHERE id = %s", purchase_id)
        await t.execute("INSERT INTO tickets (purchase_id) VALUES (%s)", purchase_id)

async def confirm_purchase(database, purchase_id: str):
    async with database.transaction() as t:
        await t.execute("UPDATE purchases SET status = 'CONFIRMED' WHERE id = %s", purchase_id)
        await events.publish({"type": "PurchaseConfirmed", "data": {"purchaseId": purchase_id}})
# [/book]

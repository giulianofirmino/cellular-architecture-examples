async def save_first_database(db, producer, id, showtime_id):
    # [book:67]
    await db.execute("INSERT INTO purchase (id, showtime_id, status) VALUES ($1, $2, $3)", id, showtime_id, "CREATED")
    await producer.send_and_wait("ticket-purchase.outbound", key=id,
                                 value={"type": "PurchaseCreated", "purchaseId": id, "showtimeId": showtime_id})
    # [/book:67]


async def save_first_event(db, producer, id, showtime_id):
    # [book:68]
    await producer.send_and_wait("ticket-purchase.outbound", key=id,
                                 value={"type": "PurchaseCreated", "purchaseId": id, "showtimeId": showtime_id})
    await db.execute("INSERT INTO purchase (id, showtime_id, status) VALUES ($1, $2, $3)", id, showtime_id, "CREATED")
    # [/book:68]

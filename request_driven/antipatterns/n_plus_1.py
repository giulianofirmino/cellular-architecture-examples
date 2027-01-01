async def day_report(ticket_purchase, movie_management, cinema_id, data):
    # [book:25]
    purchases = await ticket_purchase.do_dia(cinema_id, data)
    for purchase in purchases:
        purchase["movie"] = await movie_management.movie(purchase["movieId"])
    # [/book:25]
    return purchases

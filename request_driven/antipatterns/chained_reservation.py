async def reserve(showtimes, showtime_id, seats):
    # [book:43]
    showtime = await showtimes.reserve(showtime_id, seats)
    # [/book:43]
    return showtime

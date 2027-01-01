# [book]
async def showtime_for_purchase(connection, showtime_id: str):
    return await connection.fetchrow("""
        SELECT s.id, s.price, f.rating
          FROM showtimes s JOIN movies f ON f.id = s.movie_id
         WHERE s.id = $1""", showtime_id)

# [/book]

SELECT s.id AS showtime, s.start, s.screen,
       COUNT(a.seat) FILTER (WHERE a.purchase_id IS NULL) AS available,
       COUNT(a.seat)                                    AS total
  FROM showtimes s
  JOIN showtime_seats a ON a.showtime_id = s.id
 WHERE s.movie_id = :movie AND s.start::date = CURRENT_DATE
 GROUP BY s.id, s.start, s.screen
 ORDER BY s.start;

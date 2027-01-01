CREATE MATERIALIZED VIEW best_selling_week AS
SELECT s.movie_id, COUNT(i.id) AS tickets
  FROM purchases c
  JOIN tickets i ON i.purchase_id = c.id
  JOIN showtimes   s ON s.id = c.showtime_id
 WHERE c.status = 'CONFIRMED' AND c.created_at >= now() - interval '7 days'
 GROUP BY s.movie_id;

CREATE UNIQUE INDEX best_selling_movie ON best_selling_week (movie_id);

REFRESH MATERIALIZED VIEW CONCURRENTLY best_selling_week;

SELECT movie_id, tickets FROM best_selling_week ORDER BY tickets DESC LIMIT 10;

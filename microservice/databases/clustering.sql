CREATE TABLE our_cinema.sales (
  purchase_id STRING,
  moment   TIMESTAMP,
  cinema    STRING,
  movie     STRING,
  tickets INT64,
  amount     NUMERIC
)
PARTITION BY DATE(moment)
CLUSTER BY cinema, movie;

SELECT movie, SUM(tickets) AS tickets, SUM(amount) AS revenue
  FROM our_cinema.sales
 WHERE DATE(moment) BETWEEN '2026-11-01' AND '2026-11-30'
   AND cinema = 'Paulista'
 GROUP BY movie;

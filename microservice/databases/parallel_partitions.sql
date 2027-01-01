SET max_parallel_workers_per_gather = 4;
SET enable_partitionwise_aggregate = on;

SELECT date_trunc('month', showtime_at) AS month, COUNT(*) AS tickets
  FROM tickets
 WHERE showtime_at >= '2026-01-01' AND showtime_at < '2027-01-01'
 GROUP BY month
 ORDER BY month;

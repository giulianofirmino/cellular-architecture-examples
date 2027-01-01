CREATE TABLE sales (
  moment    TIMESTAMPTZ NOT NULL,
  cinema_id  UUID NOT NULL,
  showtime_id  UUID NOT NULL,
  tickets  INT NOT NULL,
  amount      NUMERIC(10, 2) NOT NULL
);
SELECT create_hypertable('sales', 'moment');

SELECT time_bucket('1 minute', moment) AS minute, SUM(tickets) AS tickets, SUM(amount) AS revenue
  FROM sales
 WHERE moment > now() - INTERVAL '1 hour'
 GROUP BY minute
 ORDER BY minute;

CREATE TABLE accesses_by_showtime (
  showtime_id  uuid,
  day        date,
  moment    timestamp,
  customer_id uuid,
  action       text,
  PRIMARY KEY ((showtime_id, day), moment, customer_id)
) WITH CLUSTERING ORDER BY (moment DESC)
  AND default_time_to_live = 7776000;

INSERT INTO accesses_by_showtime (showtime_id, day, moment, customer_id, action)
VALUES (?, ?, toTimestamp(now()), ?, 'chose seat');

SELECT moment, customer_id, action FROM accesses_by_showtime
 WHERE showtime_id = ? AND day = ? LIMIT 100;

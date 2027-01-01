CREATE MATERIALIZED VIEW showtime_occupancy AS
SELECT showtime_id,
       SUM(CASE WHEN type = 'TicketIssued' THEN 1 ELSE -1 END) AS tickets
FROM ticket_event
GROUP BY showtime_id;

CREATE UNIQUE INDEX showtime_occupancy_id ON showtime_occupancy (showtime_id);

REFRESH MATERIALIZED VIEW CONCURRENTLY showtime_occupancy;

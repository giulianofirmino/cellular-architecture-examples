CREATE TABLE signals (
  id       VARCHAR PRIMARY KEY,
  showtime   VARCHAR NOT NULL,
  purchase   VARCHAR NOT NULL,
  type     VARCHAR NOT NULL,
  places  INTEGER NOT NULL
);
CREATE INDEX showtime_signals ON signals (showtime);

CREATE TABLE occupancies (
  showtime       VARCHAR PRIMARY KEY,
  places      INTEGER NOT NULL,
  purchases      INTEGER NOT NULL,
  aggregated_at  TIMESTAMPTZ NOT NULL,
  issued_at   TIMESTAMPTZ
);

CREATE FUNCTION aggregate() RETURNS trigger AS $$
BEGIN
  INSERT INTO occupancies (showtime, places, purchases, aggregated_at)
  SELECT showtime, SUM(places), COUNT(*) FILTER (WHERE type = 'TicketsIssued'), now()
  FROM signals WHERE showtime = NEW.showtime GROUP BY showtime
  ON CONFLICT (showtime) DO UPDATE
    SET places = EXCLUDED.places, purchases = EXCLUDED.purchases, aggregated_at = EXCLUDED.aggregated_at;
  PERFORM pg_notify('occupancy_calculated', NEW.showtime);
  RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER signal_stored AFTER INSERT ON signals FOR EACH ROW EXECUTE FUNCTION aggregate();

SELECT showtime, places, purchases, aggregated_at FROM occupancies
WHERE issued_at IS NULL OR aggregated_at > issued_at;

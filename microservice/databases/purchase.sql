CREATE TABLE purchases (
  id          UUID PRIMARY KEY,
  customer_id  UUID NOT NULL,
  showtime_id   UUID NOT NULL,
  status    VARCHAR(20) NOT NULL DEFAULT 'RESERVED'
);

CREATE TABLE showtime_seats (
  showtime_id  UUID NOT NULL,
  seat    VARCHAR(4) NOT NULL,
  purchase_id  UUID REFERENCES purchases (id),
  PRIMARY KEY (showtime_id, seat)
);

BEGIN;
INSERT INTO purchases (id, customer_id, showtime_id) VALUES (:purchase, :customer, :showtime);
UPDATE showtime_seats SET purchase_id = :purchase
 WHERE showtime_id = :showtime AND seat IN ('F7', 'F8') AND purchase_id IS NULL;
COMMIT;

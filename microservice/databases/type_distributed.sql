ALTER DATABASE cinema SET PRIMARY REGION "sa-east1";
ALTER DATABASE cinema ADD REGION "us-east1";
ALTER DATABASE cinema ADD REGION "eu-west1";

CREATE TABLE purchases (
  id          UUID PRIMARY KEY,
  customer_id  UUID NOT NULL,
  showtime_id   UUID NOT NULL,
  status    STRING NOT NULL DEFAULT 'RESERVED'
) LOCALITY REGIONAL BY ROW;

BEGIN;
INSERT INTO purchases (id, customer_id, showtime_id) VALUES ($1, $2, $3);
UPDATE showtime_seats SET purchase_id = $1 WHERE showtime_id = $3 AND seat = 'F7' AND purchase_id IS NULL;
COMMIT;

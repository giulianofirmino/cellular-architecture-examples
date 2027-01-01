ALTER TABLE purchases CONFIGURE ZONE USING num_replicas = 5;

ALTER TABLE purchases CONFIGURE ZONE USING lease_preferences = '[[+region=sa-east1]]';

BEGIN;
INSERT INTO purchases (id, customer_id, showtime_id) VALUES ($1, $2, $3);
COMMIT;

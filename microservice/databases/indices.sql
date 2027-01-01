CREATE INDEX customer_purchases_data ON purchases (customer_id, created_at DESC);

CREATE INDEX purchases_reserved ON purchases (expires_at) WHERE status = 'RESERVED';

CREATE INDEX purchase_tickets ON tickets (purchase_id) INCLUDE (seat, code_qr);

EXPLAIN ANALYZE
SELECT id, showtime_id, status FROM purchases
 WHERE customer_id = :customer ORDER BY created_at DESC LIMIT 20;

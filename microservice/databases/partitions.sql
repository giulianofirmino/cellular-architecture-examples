CREATE TABLE tickets (
  id          UUID NOT NULL,
  purchase_id   UUID NOT NULL,
  showtime_at   TIMESTAMPTZ NOT NULL,
  seat     VARCHAR(4) NOT NULL,
  code_qr   TEXT NOT NULL,
  PRIMARY KEY (id, showtime_at)
) PARTITION BY RANGE (showtime_at);

CREATE TABLE tickets_2026_11 PARTITION OF tickets FOR VALUES FROM ('2026-11-01') TO ('2026-12-01');
CREATE TABLE tickets_2026_12 PARTITION OF tickets FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');

ALTER TABLE tickets DETACH PARTITION tickets_2025_11;

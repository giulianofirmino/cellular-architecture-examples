CREATE TABLE purchases (
  purchase_id   TEXT PRIMARY KEY,
  cpf         TEXT NOT NULL,
  showtime_id   TEXT NOT NULL,
  seats    INT  NOT NULL DEFAULT 0,
  rejected    BOOLEAN NOT NULL DEFAULT false,
  created_at   TIMESTAMPTZ NOT NULL
);
CREATE INDEX cpf_purchases ON purchases (cpf, created_at);

CREATE TABLE predictions (
  cpf         TEXT NOT NULL,
  version      TEXT NOT NULL,
  features    JSONB NOT NULL,
  score       REAL NOT NULL,
  moment     TIMESTAMPTZ NOT NULL DEFAULT now()
);

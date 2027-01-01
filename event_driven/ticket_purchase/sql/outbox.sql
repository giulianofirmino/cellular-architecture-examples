CREATE TABLE purchase (
  id          uuid PRIMARY KEY,
  customer_id  text NOT NULL,
  showtime_id   text NOT NULL,
  status      text NOT NULL,
  version      int  NOT NULL
);

CREATE TABLE outbox (
  id            uuid        PRIMARY KEY,
  aggregate_id   text        NOT NULL,
  type          text        NOT NULL,
  topic        text        NOT NULL,
  key         text        NOT NULL,
  payload       jsonb       NOT NULL,
  created_at     timestamptz NOT NULL DEFAULT now(),
  published_at  timestamptz
);

CREATE INDEX outbox_pending ON outbox (created_at) WHERE published_at IS NULL;

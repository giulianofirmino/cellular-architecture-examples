CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE decisions (
  id            UUID PRIMARY KEY,
  conversation      TEXT NOT NULL,
  agent        TEXT NOT NULL,
  author         TEXT NOT NULL CHECK (author IN ('agent', 'person')),
  version        TEXT NOT NULL,
  action          TEXT NOT NULL,
  justification TEXT NOT NULL,
  sources        JSONB NOT NULL,
  confidence     TEXT NOT NULL,
  human_review BOOLEAN NOT NULL,
  replaces     UUID REFERENCES decisions (id),
  entities     TEXT[] NOT NULL DEFAULT '{}',
  vector_status VECTOR(1024),
  moment       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX conversation_decisions ON decisions (conversation, moment DESC);
CREATE INDEX review_decisions ON decisions (moment) WHERE human_review;
CREATE INDEX entity_decisions ON decisions USING gin (entities);
CREATE INDEX precedent_decisions ON decisions USING hnsw (vector_status vector_cosine_ops);

REVOKE UPDATE, DELETE, TRUNCATE ON decisions FROM decision_store_app;
GRANT SELECT, INSERT ON decisions TO decision_store_app;

CREATE VIEW review_decisions AS
  SELECT id, conversation, agent, author, action, confidence, human_review, replaces, moment FROM decisions;
GRANT SELECT ON review_decisions TO review_bff;

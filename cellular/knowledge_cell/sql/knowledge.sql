CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE passages (
  document  TEXT NOT NULL,
  order      INT  NOT NULL,
  text      TEXT NOT NULL,
  embedding  vector(1024) NOT NULL,
  PRIMARY KEY (document, order)
);

CREATE INDEX passages_hnsw ON passages USING hnsw (embedding vector_cosine_ops);

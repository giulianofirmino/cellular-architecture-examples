-- Knowledge Memory da Base de Sinopses no PostgreSQL com pgvector: um registro por trecho
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE trechos (
  documento  TEXT NOT NULL,                 -- o filme da sinopse, ou o documento indexado
  ordem      INT  NOT NULL,                 -- posição do trecho no documento
  texto      TEXT NOT NULL,
  embedding  vector(1024) NOT NULL,         -- a dimensão do modelo de embeddings
  PRIMARY KEY (documento, ordem)
);

CREATE INDEX trechos_hnsw ON trechos USING hnsw (embedding vector_cosine_ops);

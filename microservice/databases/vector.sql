CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE movie_vectors (
  movie_id   UUID PRIMARY KEY,
  title     TEXT NOT NULL,
  synopsis    TEXT NOT NULL,
  embedding  vector(768) NOT NULL
);

CREATE INDEX movie_vectors_hnsw ON movie_vectors
  USING hnsw (embedding vector_cosine_ops);

SELECT title,
       1 - (embedding <=> :question) AS similarity
  FROM movie_vectors
 ORDER BY embedding <=> :question
 LIMIT 5;

-- Busca de filmes por similaridade no PostgreSQL com a extensão pgvector
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE filmes_vetores (
  filme_id   UUID PRIMARY KEY,
  titulo     TEXT NOT NULL,
  sinopse    TEXT NOT NULL,
  embedding  vector(768) NOT NULL          -- gerado pelo modelo de embeddings a partir da sinopse
);

-- índice aproximado (HNSW): encontra os vizinhos mais próximos sem comparar com todos os vetores
CREATE INDEX filmes_vetores_hnsw ON filmes_vetores
  USING hnsw (embedding vector_cosine_ops);

-- "filmes parecidos com o que o cliente procurou": a pergunta também vira vetor
SELECT titulo,
       1 - (embedding <=> :pergunta) AS similaridade   -- <=> é a distância de cosseno
  FROM filmes_vetores
 ORDER BY embedding <=> :pergunta
 LIMIT 5;

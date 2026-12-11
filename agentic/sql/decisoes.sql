-- Decision Store: o registro de decisões compartilhadas, no banco do serviço (PostgreSQL com pgvector)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE decisoes (
  id            UUID PRIMARY KEY,
  conversa      TEXT NOT NULL,
  agente        TEXT NOT NULL,                 -- o agente ou a pessoa que decidiu
  autor         TEXT NOT NULL CHECK (autor IN ('agente', 'pessoa')),
  versao        TEXT NOT NULL,                 -- o modelo e as instruções que decidiram
  acao          TEXT NOT NULL,
  justificativa TEXT NOT NULL,
  fontes        JSONB NOT NULL,
  confianca     TEXT NOT NULL,
  revisao_humana BOOLEAN NOT NULL,
  substitui     UUID REFERENCES decisoes (id), -- a decisão que esta corrige
  entidades     TEXT[] NOT NULL DEFAULT '{}',  -- sobre o que se decidiu: 'cliente:42', 'sessao:9001'
  situacao_vetor VECTOR(1024),                 -- a situação, para buscar precedentes
  momento       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX decisoes_conversa ON decisoes (conversa, momento DESC);
CREATE INDEX decisoes_revisao ON decisoes (momento) WHERE revisao_humana;
CREATE INDEX decisoes_entidades ON decisoes USING gin (entidades);
CREATE INDEX decisoes_precedentes ON decisoes USING hnsw (situacao_vetor vector_cosine_ops);

-- só acrescentar: a aplicação pode inserir e ler, mas não alterar nem apagar
REVOKE UPDATE, DELETE, TRUNCATE ON decisoes FROM decision_store_app;
GRANT SELECT, INSERT ON decisoes TO decision_store_app;

-- o console de revisão lê pelo seu próprio usuário, sem os dados pessoais da justificativa
CREATE VIEW decisoes_revisao AS
  SELECT id, conversa, agente, autor, acao, confianca, revisao_humana, substitui, momento FROM decisoes;
GRANT SELECT ON decisoes_revisao TO revisao_bff;

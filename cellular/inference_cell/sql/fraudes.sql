-- Semantic Memory da Detecção de Fraudes: as compras que viram features e o histórico de predições
CREATE TABLE compras (
  compra_id   TEXT PRIMARY KEY,                -- alimentada pelos eventos de compra e de pagamento
  cpf         TEXT NOT NULL,
  sessao_id   TEXT NOT NULL,
  assentos    INT  NOT NULL DEFAULT 0,
  recusada    BOOLEAN NOT NULL DEFAULT false,  -- o pagamento foi recusado
  criada_em   TIMESTAMPTZ NOT NULL
);
CREATE INDEX compras_cpf ON compras (cpf, criada_em);

CREATE TABLE predicoes (
  cpf         TEXT NOT NULL,
  versao      TEXT NOT NULL,                   -- a versão do modelo que pontuou
  features    JSONB NOT NULL,
  score       REAL NOT NULL,
  momento     TIMESTAMPTZ NOT NULL DEFAULT now()
);

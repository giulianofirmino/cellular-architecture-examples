-- Outbox da Compra de Ingressos: a tabela do negócio e a tabela dos eventos, no mesmo banco
CREATE TABLE compra (
  id          uuid PRIMARY KEY,
  cliente_id  text NOT NULL,
  sessao_id   text NOT NULL,
  status      text NOT NULL,
  versao      int  NOT NULL
);

CREATE TABLE outbox (
  id            uuid        PRIMARY KEY,               -- o id do evento: o consumidor descarta repetidos por ele
  agregado_id   text        NOT NULL,                  -- a compra que mudou
  tipo          text        NOT NULL,                  -- CompraCriada, CompraConfirmada...
  topico        text        NOT NULL,                  -- para onde o publicador envia
  chave         text        NOT NULL,                  -- a chave da partição: os eventos da compra em ordem
  payload       jsonb       NOT NULL,                  -- o evento inteiro, já no envelope
  criado_em     timestamptz NOT NULL DEFAULT now(),
  publicado_em  timestamptz                            -- nulo enquanto pendente
);

-- o publicador só lê os pendentes, na ordem em que foram criados
CREATE INDEX outbox_pendentes ON outbox (criado_em) WHERE publicado_em IS NULL;

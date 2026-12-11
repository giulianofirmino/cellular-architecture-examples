-- Particionamento dos ingressos por mês no PostgreSQL
-- os ingressos são particionados por mês da sessão: as consultas do mês leem só a sua partição
CREATE TABLE ingressos (
  id          UUID NOT NULL,
  compra_id   UUID NOT NULL,
  sessao_em   TIMESTAMPTZ NOT NULL,
  assento     VARCHAR(4) NOT NULL,
  codigo_qr   TEXT NOT NULL,
  PRIMARY KEY (id, sessao_em)                    -- a chave de partição faz parte da chave primária
) PARTITION BY RANGE (sessao_em);

CREATE TABLE ingressos_2026_11 PARTITION OF ingressos FOR VALUES FROM ('2026-11-01') TO ('2026-12-01');
CREATE TABLE ingressos_2026_12 PARTITION OF ingressos FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');

-- arquivar um mês antigo é desanexar a partição, e não apagar milhões de linhas
ALTER TABLE ingressos DETACH PARTITION ingressos_2025_11;

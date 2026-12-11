-- SQL distribuído no CockroachDB: a mesma tabela relacional, com cada linha guardada na região do cliente
ALTER DATABASE cinema SET PRIMARY REGION "sa-east1";
ALTER DATABASE cinema ADD REGION "us-east1";
ALTER DATABASE cinema ADD REGION "eu-west1";

CREATE TABLE compras (
  id          UUID PRIMARY KEY,
  cliente_id  UUID NOT NULL,
  sessao_id   UUID NOT NULL,
  situacao    STRING NOT NULL DEFAULT 'RESERVADA'
) LOCALITY REGIONAL BY ROW;                    -- cada linha mora perto de quem a usa

-- a transação continua ACID, mesmo que os dados estejam em nós diferentes
BEGIN;
INSERT INTO compras (id, cliente_id, sessao_id) VALUES ($1, $2, $3);
UPDATE assentos_sessao SET compra_id = $1 WHERE sessao_id = $3 AND assento = 'F7' AND compra_id IS NULL;
COMMIT;

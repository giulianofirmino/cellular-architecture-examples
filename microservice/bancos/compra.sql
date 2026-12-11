-- Compra de Ingressos no PostgreSQL: a compra e os seus assentos em uma única transação ACID
CREATE TABLE compras (
  id          UUID PRIMARY KEY,
  cliente_id  UUID NOT NULL,
  sessao_id   UUID NOT NULL,
  situacao    VARCHAR(20) NOT NULL DEFAULT 'RESERVADA'
);

CREATE TABLE assentos_sessao (
  sessao_id  UUID NOT NULL,
  assento    VARCHAR(4) NOT NULL,
  compra_id  UUID REFERENCES compras (id),      -- integridade referencial
  PRIMARY KEY (sessao_id, assento)              -- um assento existe uma única vez por sessão
);

-- reservar: ou a compra e todos os assentos são gravados, ou nada é
BEGIN;
INSERT INTO compras (id, cliente_id, sessao_id) VALUES (:compra, :cliente, :sessao);
UPDATE assentos_sessao SET compra_id = :compra
 WHERE sessao_id = :sessao AND assento IN ('F7', 'F8') AND compra_id IS NULL;
-- se menos de dois assentos foram atualizados, alguém chegou antes: ROLLBACK
COMMIT;

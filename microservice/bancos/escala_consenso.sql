-- Replicação por consenso no CockroachDB: cada parte (range) da tabela é um grupo Raft
-- cinco réplicas por parte: a escrita é confirmada quando três concordam, e o banco sobrevive à queda de duas
ALTER TABLE compras CONFIGURE ZONE USING num_replicas = 5;

-- o líder de cada parte fica perto de quem mais escreve nela
ALTER TABLE compras CONFIGURE ZONE USING lease_preferences = '[[+region=sa-east1]]';

-- a transação não muda: o consenso acontece por baixo, em cada parte que ela toca
BEGIN;
INSERT INTO compras (id, cliente_id, sessao_id) VALUES ($1, $2, $3);
COMMIT;

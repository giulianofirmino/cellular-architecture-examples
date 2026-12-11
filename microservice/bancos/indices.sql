-- Índices da Compra de Ingressos no PostgreSQL
-- consulta mais frequente: as compras de um cliente, das mais recentes para as mais antigas
CREATE INDEX compras_cliente_data ON compras (cliente_id, criada_em DESC);

-- índice parcial: só as reservas ainda abertas, que o job de expiração percorre a cada minuto
CREATE INDEX compras_reservadas ON compras (expira_em) WHERE situacao = 'RESERVADA';

-- índice de cobertura: a tela de ingressos lê tudo do índice, sem ir à tabela
CREATE INDEX ingressos_compra ON ingressos (compra_id) INCLUDE (assento, codigo_qr);

-- conferir se o índice é usado, e não supor
EXPLAIN ANALYZE
SELECT id, sessao_id, situacao FROM compras
 WHERE cliente_id = :cliente ORDER BY criada_em DESC LIMIT 20;

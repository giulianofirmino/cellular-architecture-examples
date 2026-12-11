-- Processamento paralelo por partição no PostgreSQL
-- cada mês é uma partição de ingressos; cada processo agrega a sua, e o resultado junta as somas parciais
SET max_parallel_workers_per_gather = 4;          -- até quatro processos na mesma consulta
SET enable_partitionwise_aggregate = on;          -- agrega dentro de cada partição antes de juntar

SELECT date_trunc('month', sessao_em) AS mes, COUNT(*) AS ingressos
  FROM ingressos
 WHERE sessao_em >= '2026-01-01' AND sessao_em < '2027-01-01'   -- só as partições do ano
 GROUP BY mes
 ORDER BY mes;

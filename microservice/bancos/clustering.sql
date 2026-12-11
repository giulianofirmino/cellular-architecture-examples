-- Clustering no Google BigQuery: as vendas por dia, ordenadas por cinema e filme dentro de cada dia
CREATE TABLE nosso_cinema.vendas (
  compra_id STRING,
  momento   TIMESTAMP,
  cinema    STRING,
  filme     STRING,
  ingressos INT64,
  valor     NUMERIC
)
PARTITION BY DATE(momento)          -- uma partição por dia
CLUSTER BY cinema, filme;           -- dentro do dia, as linhas ficam em blocos ordenados por cinema e filme

-- a consulta lê só as partições do mês e, nelas, só os blocos do cinema
SELECT filme, SUM(ingressos) AS ingressos, SUM(valor) AS receita
  FROM nosso_cinema.vendas
 WHERE DATE(momento) BETWEEN '2026-11-01' AND '2026-11-30'
   AND cinema = 'Paulista'
 GROUP BY filme;

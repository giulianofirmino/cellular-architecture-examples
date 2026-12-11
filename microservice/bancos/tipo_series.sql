-- Séries temporais no TimescaleDB: as vendas medidas pelo tempo e agregadas por intervalo
CREATE TABLE vendas (
  momento    TIMESTAMPTZ NOT NULL,
  cinema_id  UUID NOT NULL,
  sessao_id  UUID NOT NULL,
  ingressos  INT NOT NULL,
  valor      NUMERIC(10, 2) NOT NULL
);
SELECT create_hypertable('vendas', 'momento');             -- partições automáticas por tempo

-- vendas por minuto na última hora, para o painel da estreia
SELECT time_bucket('1 minute', momento) AS minuto, SUM(ingressos) AS ingressos, SUM(valor) AS receita
  FROM vendas
 WHERE momento > now() - INTERVAL '1 hour'
 GROUP BY minuto
 ORDER BY minuto;

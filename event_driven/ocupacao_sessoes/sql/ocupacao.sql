-- Event Aggregation em um banco relacional: a tabela gravada pelo JDBC Sink, agregada pelo GROUP BY
CREATE MATERIALIZED VIEW ocupacao_sessao AS
SELECT sessao_id,
       SUM(CASE WHEN tipo = 'IngressoEmitido' THEN 1 ELSE -1 END) AS ingressos
FROM ingresso_evento
GROUP BY sessao_id;

CREATE UNIQUE INDEX ocupacao_sessao_id ON ocupacao_sessao (sessao_id);

-- atualiza o resultado sem bloquear as leituras
REFRESH MATERIALIZED VIEW CONCURRENTLY ocupacao_sessao;

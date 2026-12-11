-- Data Lake: os eventos de compra, guardados como chegaram, consultados no Amazon Athena
CREATE EXTERNAL TABLE eventos_compra (
  id             string,
  type           string,
  time           timestamp,
  correlationid  string,
  data           string                     -- o conteúdo do evento, ainda em JSON
)
PARTITIONED BY (dia string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://nosso-cinema-lake/brutos/compras/';

-- o esquema é aplicado na leitura: quem consulta decide o que cada campo significa
SELECT json_extract_scalar(data, '$.sessaoId') AS sessao, COUNT(*) AS compras
  FROM eventos_compra
 WHERE dia = '2026-11-27' AND type = 'CompraConfirmada'
 GROUP BY 1;

-- Lakehouse: uma tabela Apache Iceberg sobre os arquivos do lake, no Spark SQL
CREATE TABLE lakehouse.vendas (
  compra_id  STRING,
  sessao_id  STRING,
  filme      STRING,
  cidade     STRING,
  momento    TIMESTAMP,
  valor      DECIMAL(10, 2)
) USING iceberg
PARTITIONED BY (days(momento));

-- uma carga transacional: as linhas novas entram, as corrigidas são atualizadas, tudo ou nada
MERGE INTO lakehouse.vendas v
USING novas_vendas n ON v.compra_id = n.compra_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- a tabela como estava em uma data passada: as versões ficam guardadas
SELECT cidade, SUM(valor) AS receita
  FROM lakehouse.vendas TIMESTAMP AS OF '2026-11-01 00:00:00'
 GROUP BY cidade;

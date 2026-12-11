-- Compressão colunar no ClickHouse: o histórico de acessos ao site, para análise
CREATE TABLE acessos (
  momento    DateTime          CODEC(Delta, ZSTD),  -- grava a diferença entre momentos vizinhos, que é pequena
  cidade     LowCardinality(String),               -- poucas cidades: um dicionário guarda cada nome uma vez
  cinema     LowCardinality(String),
  acao       LowCardinality(String),               -- 'viu', 'escolheu assento', 'pagou'
  cliente_id UUID,
  duracao_ms UInt32            CODEC(T64, ZSTD)     -- números pequenos ocupam poucos bits
) ENGINE = MergeTree
ORDER BY (cidade, momento);

-- a pergunta lê só as colunas acao e cidade, já comprimidas, e não as linhas inteiras
SELECT cidade, countIf(acao = 'pagou') / countIf(acao = 'viu') AS conversao
  FROM acessos
 WHERE momento >= now() - INTERVAL 30 DAY
 GROUP BY cidade;

-- quanto cada coluna ocupa, comprimida e sem compressão
SELECT name, formatReadableSize(data_compressed_bytes)   AS comprimida,
             formatReadableSize(data_uncompressed_bytes) AS original
  FROM system.columns WHERE table = 'acessos';

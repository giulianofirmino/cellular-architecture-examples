CREATE TABLE accesses (
  moment    DateTime          CODEC(Delta, ZSTD),
  city     LowCardinality(String),
  cinema     LowCardinality(String),
  action       LowCardinality(String),
  customer_id UUID,
  duration_ms UInt32            CODEC(T64, ZSTD)
) ENGINE = MergeTree
ORDER BY (city, moment);

SELECT city, countIf(action = 'paid') / countIf(action = 'saw') AS conversion
  FROM accesses
 WHERE moment >= now() - INTERVAL 30 DAY
 GROUP BY city;

SELECT name, formatReadableSize(data_compressed_bytes)   AS compressed,
             formatReadableSize(data_uncompressed_bytes) AS original
  FROM system.columns WHERE table = 'accesses';

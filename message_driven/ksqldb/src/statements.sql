CREATE STREAM filmes_brutos (id INT KEY, titulo VARCHAR, genero VARCHAR)
  WITH (KAFKA_TOPIC = 'filmes', PARTITIONS = 1, VALUE_FORMAT = 'JSON');

CREATE STREAM filmes WITH (KAFKA_TOPIC = 'filmes_tratados', PARTITIONS = 1) AS
  SELECT id,
         SPLIT(titulo, '::')[1]                 AS titulo,
         CAST(SPLIT(titulo, '::')[2] AS INT)    AS ano,
         genero
  FROM filmes_brutos;

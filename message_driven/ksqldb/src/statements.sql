CREATE STREAM raw_movies (id INT KEY, title VARCHAR, genre VARCHAR)
  WITH (KAFKA_TOPIC = 'movies', PARTITIONS = 1, VALUE_FORMAT = 'JSON');

CREATE STREAM movies WITH (KAFKA_TOPIC = 'movies_handled', PARTITIONS = 1) AS
  SELECT id,
         SPLIT(title, '::')[1]                 AS title,
         CAST(SPLIT(title, '::')[2] AS INT)    AS year,
         genre
  FROM raw_movies;

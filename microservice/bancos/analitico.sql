-- Modelo estrela das vendas de ingressos no Data Warehouse (por exemplo, Amazon Redshift)
CREATE TABLE dim_filme   (filme_sk   INT PRIMARY KEY, titulo TEXT, genero TEXT, classificacao TEXT);
CREATE TABLE dim_cinema  (cinema_sk  INT PRIMARY KEY, nome TEXT, cidade TEXT, estado TEXT);
CREATE TABLE dim_data    (data_sk    INT PRIMARY KEY, data DATE, dia_semana TEXT, mes INT, ano INT, feriado BOOLEAN);
CREATE TABLE dim_cliente (cliente_sk INT PRIMARY KEY, faixa_etaria TEXT, cidade TEXT, categoria_cliente TEXT);

-- a tabela de fatos: uma linha por ingresso vendido, com as medidas e as chaves das dimensões
CREATE TABLE fato_vendas (
  filme_sk    INT REFERENCES dim_filme,
  cinema_sk   INT REFERENCES dim_cinema,
  data_sk     INT REFERENCES dim_data,
  cliente_sk  INT REFERENCES dim_cliente,
  ingressos   INT,
  valor       NUMERIC(10, 2)
)
DISTKEY (filme_sk) SORTKEY (data_sk);       -- no Redshift: distribuição entre os nós e ordem no disco

-- "quanto cada gênero vendeu por cidade nos fins de semana deste ano?"
SELECT f.genero, c.cidade, SUM(v.ingressos) AS ingressos, SUM(v.valor) AS receita
  FROM fato_vendas v
  JOIN dim_filme  f ON f.filme_sk  = v.filme_sk
  JOIN dim_cinema c ON c.cinema_sk = v.cinema_sk
  JOIN dim_data   d ON d.data_sk   = v.data_sk
 WHERE d.ano = 2026 AND d.dia_semana IN ('sábado', 'domingo')
 GROUP BY f.genero, c.cidade
 ORDER BY receita DESC;

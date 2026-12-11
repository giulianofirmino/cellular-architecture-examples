-- Materialized view dos filmes mais vendidos no PostgreSQL
-- a junção e a soma sobre as compras rodam uma vez, e não a cada leitura da página inicial
CREATE MATERIALIZED VIEW mais_vendidos_da_semana AS
SELECT s.filme_id, COUNT(i.id) AS ingressos
  FROM compras c
  JOIN ingressos i ON i.compra_id = c.id
  JOIN sessoes   s ON s.id = c.sessao_id
 WHERE c.situacao = 'CONFIRMADA' AND c.criada_em >= now() - interval '7 days'
 GROUP BY s.filme_id;

-- o índice único permite atualizar a view sem bloquear quem a lê
CREATE UNIQUE INDEX mais_vendidos_filme ON mais_vendidos_da_semana (filme_id);

-- a cada cinco minutos, um job recalcula a view; as leituras continuam no resultado anterior
REFRESH MATERIALIZED VIEW CONCURRENTLY mais_vendidos_da_semana;

-- a página inicial lê o resultado pronto
SELECT filme_id, ingressos FROM mais_vendidos_da_semana ORDER BY ingressos DESC LIMIT 10;

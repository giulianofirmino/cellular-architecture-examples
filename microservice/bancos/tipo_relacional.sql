-- Relacional: uma pergunta nova, respondida por junção, sem preparar o banco para ela
SELECT s.id AS sessao, s.inicio, s.sala,
       COUNT(a.assento) FILTER (WHERE a.compra_id IS NULL) AS livres,
       COUNT(a.assento)                                    AS total
  FROM sessoes s
  JOIN assentos_sessao a ON a.sessao_id = s.id
 WHERE s.filme_id = :filme AND s.inicio::date = CURRENT_DATE
 GROUP BY s.id, s.inicio, s.sala
 ORDER BY s.inicio;

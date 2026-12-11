-- Colunar larga no Cassandra: uma partição por sessão e dia, com as linhas ordenadas pelo momento
CREATE TABLE acessos_por_sessao (
  sessao_id  uuid,
  dia        date,
  momento    timestamp,
  cliente_id uuid,
  acao       text,                                   -- 'viu', 'escolheu assento', 'pagou'
  PRIMARY KEY ((sessao_id, dia), momento, cliente_id)
) WITH CLUSTERING ORDER BY (momento DESC)
  AND default_time_to_live = 7776000;               -- 90 dias: o histórico expira sozinho

-- a escrita é só um acréscimo à partição, e aguenta milhares por segundo
INSERT INTO acessos_por_sessao (sessao_id, dia, momento, cliente_id, acao)
VALUES (?, ?, toTimestamp(now()), ?, 'escolheu assento');

-- a leitura vai a uma única partição, já na ordem certa
SELECT momento, cliente_id, acao FROM acessos_por_sessao
 WHERE sessao_id = ? AND dia = ? LIMIT 100;

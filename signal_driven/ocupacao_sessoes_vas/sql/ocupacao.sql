-- a mesma célula em um banco relacional (PostgreSQL): o banco agrega e avisa cada nova agregação
CREATE TABLE sinais (
  id       VARCHAR PRIMARY KEY,                 -- o id do envelope: a reentrega não duplica
  sessao   VARCHAR NOT NULL,
  compra   VARCHAR NOT NULL,
  tipo     VARCHAR NOT NULL,
  lugares  INTEGER NOT NULL                     -- +N para IngressosEmitidos, -1 para IngressoCancelado
);
CREATE INDEX sinais_sessao ON sinais (sessao);

CREATE TABLE ocupacoes (
  sessao       VARCHAR PRIMARY KEY,
  lugares      INTEGER NOT NULL,
  compras      INTEGER NOT NULL,
  agregada_em  TIMESTAMPTZ NOT NULL,
  emitida_em   TIMESTAMPTZ                      -- o publicador grava depois de emitir
);

-- a agregação: um GROUP BY sobre os sinais da sessão, gravado a cada sinal novo
CREATE FUNCTION agregar() RETURNS trigger AS $$
BEGIN
  INSERT INTO ocupacoes (sessao, lugares, compras, agregada_em)
  SELECT sessao, SUM(lugares), COUNT(*) FILTER (WHERE tipo = 'IngressosEmitidos'), now()
  FROM sinais WHERE sessao = NEW.sessao GROUP BY sessao
  ON CONFLICT (sessao) DO UPDATE
    SET lugares = EXCLUDED.lugares, compras = EXCLUDED.compras, agregada_em = EXCLUDED.agregada_em;
  PERFORM pg_notify('ocupacao_calculada', NEW.sessao);    -- avisa o publicador da célula
  RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER sinal_guardado AFTER INSERT ON sinais FOR EACH ROW EXECUTE FUNCTION agregar();

-- o que o publicador emite: ao ser avisado, e ao reiniciar, as agregações ainda não emitidas
SELECT sessao, lugares, compras, agregada_em FROM ocupacoes
WHERE emitida_em IS NULL OR agregada_em > emitida_em;

-- Schema per service no PostgreSQL: cada serviço é dono do seu esquema e só enxerga ele
CREATE ROLE compra_app LOGIN;
CREATE ROLE gestao_filmes_app LOGIN;
CREATE ROLE acumulo_pontos_app LOGIN;

CREATE SCHEMA compras AUTHORIZATION compra_app;          -- o dono cria tabelas e migrações
CREATE SCHEMA filmes  AUTHORIZATION gestao_filmes_app;
CREATE SCHEMA pontos  AUTHORIZATION acumulo_pontos_app;

REVOKE ALL ON SCHEMA compras, filmes, pontos FROM PUBLIC;  -- ninguém mais enxerga
ALTER ROLE compra_app         SET search_path = compras;
ALTER ROLE gestao_filmes_app  SET search_path = filmes;
ALTER ROLE acumulo_pontos_app SET search_path = pontos;

-- limites por serviço: um serviço não esgota as conexões nem trava o servidor dos outros
ALTER ROLE acumulo_pontos_app CONNECTION LIMIT 20;
ALTER ROLE acumulo_pontos_app SET statement_timeout = '2s';

-- errado: dar a outro serviço acesso direto às tabelas do dono
-- GRANT SELECT ON compras.compras TO acumulo_pontos_app;

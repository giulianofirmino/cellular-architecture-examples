-- um banco, um esquema por módulo, e cada módulo só enxerga o seu
CREATE SCHEMA compra_ingressos;
CREATE SCHEMA gestao_filmes;

CREATE ROLE compra_ingressos_app LOGIN;
CREATE ROLE gestao_filmes_app LOGIN;

GRANT USAGE, CREATE ON SCHEMA compra_ingressos TO compra_ingressos_app;
GRANT USAGE, CREATE ON SCHEMA gestao_filmes TO gestao_filmes_app;
ALTER ROLE compra_ingressos_app SET search_path = compra_ingressos;
ALTER ROLE gestao_filmes_app SET search_path = gestao_filmes;

-- uma junção entre os módulos falha: "permission denied for schema gestao_filmes"
-- SELECT c.id, f.titulo FROM compra_ingressos.compra c JOIN gestao_filmes.filme f ON ...

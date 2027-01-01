CREATE ROLE purchase_app LOGIN;
CREATE ROLE movie_management_app LOGIN;
CREATE ROLE point_accrual_app LOGIN;

CREATE SCHEMA purchases AUTHORIZATION purchase_app;
CREATE SCHEMA movies  AUTHORIZATION movie_management_app;
CREATE SCHEMA points  AUTHORIZATION point_accrual_app;

REVOKE ALL ON SCHEMA purchases, movies, points FROM PUBLIC;
ALTER ROLE purchase_app         SET search_path = purchases;
ALTER ROLE movie_management_app  SET search_path = movies;
ALTER ROLE point_accrual_app SET search_path = points;

ALTER ROLE point_accrual_app CONNECTION LIMIT 20;
ALTER ROLE point_accrual_app SET statement_timeout = '2s';

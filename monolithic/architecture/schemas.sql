CREATE SCHEMA ticket_purchase;
CREATE SCHEMA movie_management;

CREATE ROLE ticket_purchase_app LOGIN;
CREATE ROLE movie_management_app LOGIN;

GRANT USAGE, CREATE ON SCHEMA ticket_purchase TO ticket_purchase_app;
GRANT USAGE, CREATE ON SCHEMA movie_management TO movie_management_app;
ALTER ROLE ticket_purchase_app SET search_path = ticket_purchase;
ALTER ROLE movie_management_app SET search_path = movie_management;

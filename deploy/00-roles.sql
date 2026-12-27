-- For an isolated deployment database, run once as the schema owner via psql.
\set ON_ERROR_STOP on
\getenv service_password RAG_SERVICE_PASSWORD
CREATE ROLE rag_search NOLOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS;
CREATE ROLE rag_service LOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS PASSWORD :'service_password';
GRANT rag_search TO rag_service;
GRANT USAGE ON SCHEMA public TO rag_service, rag_search;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

#!/bin/sh
set -eu

# The image bootstrap account creates roles only. Django runs as a separate,
# non-superuser migration owner; web traffic uses a non-owner, NOBYPASSRLS role.
psql --set=ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password TELIX_APP_PASSWORD
\getenv migration_password TELIX_MIGRATOR_PASSWORD
CREATE ROLE telix_migrator
  WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS
  PASSWORD :'migration_password';
CREATE ROLE telix_app
  WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS
  PASSWORD :'app_password';
CREATE DATABASE telix OWNER telix_migrator;
GRANT CONNECT ON DATABASE telix TO telix_app;
\connect telix
GRANT USAGE ON SCHEMA public TO telix_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE telix_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO telix_app;
ALTER DEFAULT PRIVILEGES FOR ROLE telix_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO telix_app;
SQL

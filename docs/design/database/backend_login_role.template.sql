-- TEMPLATE, not a migration: the restricted backend login used by the pipeline. It was created on 20 Dec 2026.
-- The real password is generated locally, kept only in the git-ignored .env (RESOLVEUPI_BACKEND_DSN) and is never in the repository.
-- To avoid showing the password in any tool or log, it was sent as a SCRAM-SHA-256 verifier computed locally (PostgreSQL accepts
-- a pre-hashed value in PASSWORD). Do not commit a real verifier either.
create role resolveupi_backend with login nosuperuser nocreatedb nocreaterole noreplication nobypassrls inherit connection limit 10
  password '<SCRAM-SHA-256 verifier or a strong generated password>';
grant resolveupi_agent to resolveupi_backend;                       -- the only membership; resolveupi_agent itself stays NOLOGIN
alter role resolveupi_backend set statement_timeout = '30s';
alter role resolveupi_backend set idle_in_transaction_session_timeout = '60s';
-- Connection: the free plan's direct host (db.<ref>.supabase.co) is IPv6 only; use the session pooler, user "resolveupi_backend.<ref>", port 5432, sslmode=require.

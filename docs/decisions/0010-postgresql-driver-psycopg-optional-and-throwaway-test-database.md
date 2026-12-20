# PostgreSQL driver (psycopg 3) for the optional database layer, and a throwaway test database

**Status: adopted by Rudra Mehta on 20 December 2026 (working alone). Not yet confirmed by anyone else. The driver is not yet a runtime dependency of the website or the pipeline.**

## Context
ADR 0002 keeps the project on the Python standard library. The standard library has no PostgreSQL client. We now have a Supabase (PostgreSQL) project and a design for storing synthetic pipeline runs, officer decisions and audit records in the officer workspace (`docs/design/database/`). The least-privilege backend role approved for the server needs a real PostgreSQL connection with transactions, which the HTTP-only `supabase_client.py` (PostgREST over `urllib`) cannot give: it cannot connect as a dedicated database role, cannot run a multi-table transaction, and would need `mock_bank` exposed over the public API.

## Decision
1. **psycopg 3 (`psycopg[binary]`) is the PostgreSQL driver** for the database layer and for `tools/load_dev_data.py`. It is imported lazily, only where a database is used, and the pipeline, the website server, the evaluation and all 226 tests run without it. Until the database integration has been verified, nothing in the runtime path imports it, and the existing JSON-based functionality stays as it is.
2. **It is not added to a requirements file yet.** When the database integration is approved it will be added as an optional extra, with the version pinned, in the same change.
3. **Test database: `pgserver` plus `psycopg` in a throwaway virtual environment outside the repository**, used only by `tools/validate_migrations.py`. `pgserver` bundles PostgreSQL binaries and runs a private server in a temporary folder that is deleted afterwards. It is a developer tool, never a project dependency.
4. **Connection strings (with passwords) live only in `.env` or the shell**, never in the repository.

## Alternatives considered
- **No driver, PostgREST over `urllib` (current helper):** keeps ADR 0002 intact, but cannot use a dedicated role or transactions and would need the mock banking schema exposed through the public API. Rejected for the backend; the helper stays for what it does.
- **`pg8000` (pure Python):** no compiled wheel, but slower and a smaller user base. Possible fallback if `psycopg[binary]` ever fails to install.
- **`asyncpg`:** needs an async server; ours is synchronous.
- **Docker or a Windows PostgreSQL installer for testing:** heavier and leave software on the machine; the user chose the pip route.

## Consequences and limits
- The first non-standard-library dependency in the runtime path, once adopted. It is installed from PyPI and is therefore supply-chain surface: pin it and review upgrades.
- The migrations were validated on **PostgreSQL 17.12** (official EDB portable binaries, `postgresql-17.12-1-windows-x64-binaries.zip`, 386,263,884 bytes, SHA-256 `a2cd8a774389347b70be7748ac4a37ef43cb6ee539c5fc3e85ae264b15e4a04c`, extracted into a temporary folder outside the repository and run by hand on a loopback port; no service installed) and on 16.2 (`pgserver`). The Supabase project reports 17.12. We computed the hash ourselves; EDB does not publish one for us to compare, so the download is verified by size only.
- Licences of `psycopg` and `pgserver` have not been checked by us; check before any redistribution.
- Supabase's own `auth` schema and roles are imitated by a small shim (`docs/design/database/test_support/supabase_shim.sql`), so the migrations are validated against a lookalike, not against Supabase itself.

# Database design

`DESIGN.md`: tables, ER diagram, RLS, decisions, integrity rules. `VALIDATION_REPORT.md` and `RESULTING_SCHEMA.md`: results of `tools/validate_migrations.py` on a throwaway PostgreSQL (the real SQL is in `supabase/migrations/`). `test_support/supabase_shim.sql`: test-only imitation of Supabase's `auth` schema and roles, never applied anywhere real.

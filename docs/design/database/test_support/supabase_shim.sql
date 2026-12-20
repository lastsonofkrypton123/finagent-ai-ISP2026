-- TEST ONLY. Imitates the parts of Supabase the migrations rely on, so they can be validated on a plain PostgreSQL.
-- Never applied to the real project (Supabase already has all of this).
create schema if not exists auth;
create table auth.users (id uuid primary key default gen_random_uuid(), email text);
create function auth.uid() returns uuid language sql stable as
$$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;

do $$ begin
  create role anon nologin;
  create role authenticated nologin;
  create role service_role nologin bypassrls;
end $$;
grant usage on schema public to anon, authenticated, service_role;
-- Supabase gives these roles broad default rights on new public tables; the migrations must then take them away.
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;
alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;

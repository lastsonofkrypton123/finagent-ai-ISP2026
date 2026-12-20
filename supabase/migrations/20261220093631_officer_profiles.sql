-- Migration 0002: who may use the system. No automatic profile on sign-up: an admin creates the row.
create table public.officer_profiles (
  id         uuid primary key references auth.users (id) on delete cascade,
  full_name  text not null,
  role       public.officer_role not null,
  active     boolean not null default true,
  created_at timestamptz not null default now()
);

-- Helper functions live in schema `private`, which is NOT exposed by the Supabase API (only public and graphql_public are),
-- so they cannot be called as RPC. SECURITY DEFINER so RLS policies can call them without recursion; the search path is
-- empty, so every name in them is schema-qualified and nothing can be hijacked through a user-created object.
create schema private;
revoke all on schema private from public, anon, authenticated;
grant usage on schema private to authenticated;          -- policies run as the caller and must be able to reach these functions

create function private.my_role() returns public.officer_role
language sql stable security definer set search_path = '' as
$$ select role from public.officer_profiles where id = (select auth.uid()) and active $$;

create function private.is_officer() returns boolean
language sql stable security definer set search_path = '' as
$$ select coalesce(private.my_role() in ('officer', 'senior_officer', 'admin'), false) $$;

revoke all on function private.my_role(), private.is_officer() from public, anon;
grant execute on function private.my_role(), private.is_officer() to authenticated;

-- Migration 0007: role policy for officer decisions and the audit log (owner's decisions of 22 Dec 2026; ADR 0011).
-- NOT APPLIED to the live project yet. Apply only in the order in docs/planning/RBAC_DEPLOYMENT_SEQUENCE.md.
-- After applying, rename this file to the version Supabase records (as for migrations 1 to 6).
--
--  1. An override needs a written justification (at least 10 characters once every kind of leading and trailing blank is
--     removed: tabs, line breaks, Unicode spaces and invisible characters, not only ordinary spaces). Every other check stays.
--  2. Escalated cases (the recommendation says escalate, or an officer already referred the case): any officer may refer;
--     only a senior officer or an admin may approve or override. The database enforces this, not only the page.
--  3. Officers and senior officers read audit entries they made, or entries on runs where they recorded a decision.
--     Auditors and admins still read the whole log.
--  4. The database writes the audit entry for every decision in the same transaction as the decision; for an override the
--     entry carries the written justification.
--     The web server used to write it afterwards (and could fail). While old and new server versions can both run, an insert of
--     the same entry by the backend login is ignored, so a decision never has two audit entries and never has none.

-- 1. Written justification for overrides. btrim() alone removes only ordinary spaces, so the blank characters are listed
--    explicitly (the same set as BLANK in src/resolveupi/decisions.py; a test keeps them equal).
alter table public.officer_decisions add constraint officer_decisions_override_needs_reason
  check (decision <> 'overridden' or char_length(btrim(coalesce(notes, ''),
    E'\u0009\u000A\u000B\u000C\u000D\u001C\u001D\u001E\u001F\u0020\u0085\u00A0\u1680\u180E\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200A\u200B\u200C\u200D\u2028\u2029\u202F\u205F\u2060\u3000\uFEFF')) >= 10);

-- 2. Escalated cases
create function private.run_is_escalated(p_run uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.recommendations r where r.run_id = p_run and r.escalate)
      or exists (select 1 from public.officer_decisions d where d.run_id = p_run and d.decision = 'rejected_escalate') $$;
revoke all on function private.run_is_escalated(uuid) from public, anon;
grant execute on function private.run_is_escalated(uuid) to authenticated;

drop policy decisions_insert on public.officer_decisions;
create policy decisions_insert on public.officer_decisions for insert to authenticated
  with check (private.is_officer() and officer_id = (select auth.uid()) and private.run_visible(run_id)
              and (decision <> 'overridden' or private.my_role() in ('senior_officer', 'admin'))
              -- referring a case is open to every officer; resolving an escalated case is not
              and (decision = 'rejected_escalate' or not private.run_is_escalated(run_id)
                   or private.my_role() in ('senior_officer', 'admin')));

-- 3. Audit visibility
create function private.i_decided(p_run uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.officer_decisions d where d.run_id = p_run and d.officer_id = (select auth.uid())) $$;
revoke all on function private.i_decided(uuid) from public, anon;
grant execute on function private.i_decided(uuid) to authenticated;

drop policy audit_read on public.audit_log;
create policy audit_read on public.audit_log for select to authenticated using (
  private.my_role() in ('auditor', 'admin')
  or (private.is_officer() and (actor_id = (select auth.uid()) or (run_id is not null and private.i_decided(run_id)))));

-- 4. Atomic audit of decisions
create function private.audit_officer_decision() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, run_id, details)
  values ('officer', new.officer_id, 'officer_decision_' || new.decision::text, 'officer_decisions', new.id, new.run_id,
          jsonb_build_object('source', 'database', 'decision_id', new.id, 'override_action', new.override_action,
                             'justification', case when new.decision = 'overridden' then new.notes end,
                             'reply_edited', new.final_reply_text is not null));
  return new;
end $$;
create trigger officer_decisions_audit after insert on public.officer_decisions
  for each row execute function private.audit_officer_decision();
revoke all on function private.audit_officer_decision() from public, anon, authenticated;

-- Transition guard: the previous web server version inserts 'officer_decision_*' audit rows itself, as the backend login.
-- Once the line above exists those rows would be duplicates, so they are dropped here (only for members of resolveupi_agent,
-- only for these actions). Every other audit entry the backend writes is unaffected. Remove this guard in a later migration,
-- after no server version that writes decision audit entries is deployed (docs/planning/RBAC_DEPLOYMENT_SEQUENCE.md).
create function private.skip_backend_decision_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  -- Only a direct insert is a server's copy. The database's own entry arrives from inside the decision trigger (depth 2)
  -- and is always kept, whatever roles the session holds.
  if pg_catalog.pg_trigger_depth() = 1 and new.action like 'officer\_decision\_%' and exists (
       select 1 from pg_catalog.pg_auth_members m
       join pg_catalog.pg_roles agent on agent.oid = m.roleid and agent.rolname = 'resolveupi_agent'
       join pg_catalog.pg_roles u on u.oid = m.member and u.rolname = session_user) then
    return null;
  end if;
  return new;
end $$;
create trigger audit_log_skip_backend_decision_audit before insert on public.audit_log
  for each row execute function private.skip_backend_decision_audit();
revoke all on function private.skip_backend_decision_audit() from public, anon, authenticated;

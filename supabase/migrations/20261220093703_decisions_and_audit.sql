-- Migration 0005: the human decision and the audit log. Both append-only.
create table public.officer_decisions (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references public.pipeline_runs (id),
  officer_id uuid not null references public.officer_profiles (id),
  decision public.decision_kind not null,
  checklist jsonb not null,
  final_reply_text text,                 -- possibly edited by the officer; still not sent
  override_action text references public.ref_actions (code),
  notes text,
  decided_at timestamptz not null default now(),
  check ((decision = 'overridden') = (override_action is not null)),
  -- Approving or overriding needs all three review ticks; only a rejection (which escalates) may skip them.
  constraint officer_decisions_approval_needs_checks check (decision = 'rejected_escalate' or checklist = '[true, true, true]'::jsonb)
);

-- ... and needs a recommendation to approve or override.
create function private.check_decision_has_recommendation() returns trigger
language plpgsql security definer set search_path = '' as $$   -- definer: the answer must not depend on what the caller may see
begin
  if new.decision in ('approved', 'overridden')
     and not exists (select 1 from public.recommendations r where r.run_id = new.run_id) then
    raise exception 'there is no recommendation on this run to approve or override'
      using errcode = '23514', constraint = 'officer_decisions_needs_recommendation';
  end if;
  return new;
end $$;
create trigger officer_decisions_needs_recommendation before insert on public.officer_decisions
  for each row execute function private.check_decision_has_recommendation();
revoke all on function private.check_decision_has_recommendation() from public, anon, authenticated;
create index on public.officer_decisions (run_id, decided_at desc);

create table public.audit_log (
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  actor_kind text not null check (actor_kind in ('officer', 'agent', 'system')),
  actor_id uuid,
  action text not null,
  entity_type text, entity_id uuid, run_id uuid,    -- no foreign keys: the log must outlive everything
  details jsonb not null default '{}'
);
create index on public.audit_log (run_id);
create index on public.audit_log (at desc);

create function private.refuse_change() returns trigger
language plpgsql set search_path = '' as $$ begin raise exception '% is append-only', tg_table_name; end $$;

create trigger audit_log_no_update before update or delete on public.audit_log
  for each row execute function private.refuse_change();
create trigger audit_log_no_truncate before truncate on public.audit_log
  for each statement execute function private.refuse_change();
create trigger officer_decisions_no_update before update or delete on public.officer_decisions
  for each row execute function private.refuse_change();

-- Role changes are always logged, whoever makes them.
create function private.log_role_change() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if tg_op = 'INSERT' or new.role is distinct from old.role or new.active is distinct from old.active then
    insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, details)
    values ('officer', auth.uid(), 'profile_changed', 'officer_profiles', new.id,
            jsonb_build_object('role', new.role, 'active', new.active));
  end if;
  return new;
end $$;
create trigger officer_profiles_audit after insert or update on public.officer_profiles
  for each row execute function private.log_role_change();
revoke all on function private.refuse_change(), private.log_role_change() from public, anon, authenticated;

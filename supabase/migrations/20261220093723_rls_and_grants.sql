-- Migration 0006: roles, grants and Row Level Security.
-- Prerequisite (dashboard, not SQL): keep mock_bank OUT of "Exposed schemas" in API settings. There is no eval_truth schema here: ground truth and the held-out set stay outside this database.

-- Server-side role for the pipeline. NOLOGIN here: the login (decision D1) is created outside the repo so no password is committed.
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'resolveupi_agent') then create role resolveupi_agent nologin; end if;
end $$;

-- Default-deny everywhere.
revoke all on all tables in schema public from anon, authenticated;
revoke all on schema mock_bank from public, anon, authenticated;
revoke all on all tables in schema mock_bank from public, anon, authenticated;

-- mock_bank: read only, agent role only.
grant usage on schema mock_bank to resolveupi_agent;
grant select on all tables in schema mock_bank to resolveupi_agent;

-- public: what each role may touch (RLS then narrows rows).
grant usage on schema public to resolveupi_agent;
grant select on public.officer_profiles, public.ref_root_causes, public.ref_actions to authenticated;
grant insert, update on public.officer_profiles to authenticated;                         -- policies limit this to admin
grant select on public.complaints, public.pipeline_runs, public.intake_claims, public.evidence_bundles,
  public.evidence_lookups, public.rule_results, public.recommendations, public.reply_drafts,
  public.officer_decisions, public.audit_log to authenticated;
grant insert on public.officer_decisions to authenticated;

grant select, insert on public.complaints, public.pipeline_runs, public.intake_claims, public.evidence_bundles,
  public.evidence_lookups, public.rule_results, public.recommendations, public.reply_drafts to resolveupi_agent;
grant select on public.officer_decisions to resolveupi_agent;
grant insert on public.audit_log to resolveupi_agent;
grant select on public.ref_root_causes, public.ref_actions to resolveupi_agent;
revoke all on all sequences in schema public from anon, authenticated;
grant usage, select on all sequences in schema public to resolveupi_agent;

alter table public.officer_profiles    enable row level security; alter table public.officer_profiles    force row level security;
alter table public.complaints          enable row level security; alter table public.complaints          force row level security;
alter table public.pipeline_runs       enable row level security; alter table public.pipeline_runs       force row level security;
alter table public.intake_claims       enable row level security; alter table public.intake_claims       force row level security;
alter table public.evidence_bundles    enable row level security; alter table public.evidence_bundles    force row level security;
alter table public.evidence_lookups    enable row level security; alter table public.evidence_lookups    force row level security;
alter table public.rule_results        enable row level security; alter table public.rule_results        force row level security;
alter table public.recommendations     enable row level security; alter table public.recommendations     force row level security;
alter table public.reply_drafts        enable row level security; alter table public.reply_drafts        force row level security;
alter table public.officer_decisions   enable row level security; alter table public.officer_decisions   force row level security;
alter table public.audit_log           enable row level security; alter table public.audit_log           force row level security;
alter table public.ref_root_causes     enable row level security;
alter table public.ref_actions         enable row level security;

-- Profiles
create policy profiles_read_own   on public.officer_profiles for select to authenticated using (id = auth.uid() or private.my_role() = 'admin');
create policy profiles_admin_write on public.officer_profiles for insert to authenticated with check (private.my_role() = 'admin');
create policy profiles_admin_update on public.officer_profiles for update to authenticated using (private.my_role() = 'admin') with check (private.my_role() = 'admin');

-- Reference tables: any active profile reads
create policy ref_causes_read  on public.ref_root_causes for select to authenticated using (private.my_role() is not null);
create policy ref_actions_read on public.ref_actions     for select to authenticated using (private.my_role() is not null);

-- Complaints: active staff
create policy complaints_read on public.complaints for select to authenticated
  using (private.my_role() is not null);
create policy complaints_agent_all on public.complaints for all to resolveupi_agent using (true) with check (true);

-- Everything hanging off a run follows the complaint's visibility
create function private.run_visible(p_run uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select private.my_role() is not null and exists (select 1 from public.pipeline_runs r where r.id = p_run) $$;
revoke all on function private.run_visible(uuid) from public, anon;
grant execute on function private.run_visible(uuid) to authenticated;

create policy runs_read on public.pipeline_runs for select to authenticated using (private.run_visible(id));
create policy intake_read on public.intake_claims for select to authenticated using (private.run_visible(run_id));
create policy bundles_read on public.evidence_bundles for select to authenticated using (private.run_visible(run_id));
create policy lookups_read on public.evidence_lookups for select to authenticated using (private.run_visible(run_id));
create policy rules_read on public.rule_results for select to authenticated using (private.run_visible(run_id));
create policy recs_read on public.recommendations for select to authenticated using (private.run_visible(run_id));
create policy drafts_read on public.reply_drafts for select to authenticated using (private.run_visible(run_id));

create policy runs_agent on public.pipeline_runs for all to resolveupi_agent using (true) with check (true);
create policy intake_agent on public.intake_claims for all to resolveupi_agent using (true) with check (true);
create policy bundles_agent on public.evidence_bundles for all to resolveupi_agent using (true) with check (true);
create policy lookups_agent on public.evidence_lookups for all to resolveupi_agent using (true) with check (true);
create policy rules_agent on public.rule_results for all to resolveupi_agent using (true) with check (true);
create policy recs_agent on public.recommendations for all to resolveupi_agent using (true) with check (true);
create policy drafts_agent on public.reply_drafts for all to resolveupi_agent using (true) with check (true);

-- Officer decisions: read by staff, insert only as oneself and only as an officer who can see the run
create policy decisions_read on public.officer_decisions for select to authenticated using (private.run_visible(run_id));
create policy decisions_insert on public.officer_decisions for insert to authenticated
  with check (private.is_officer() and officer_id = auth.uid() and private.run_visible(run_id)
              and (decision <> 'overridden' or private.my_role() in ('senior_officer', 'admin')));
create policy decisions_agent_read on public.officer_decisions for select to resolveupi_agent using (true);

-- Audit log: auditors and admins read; the agent role appends
create policy audit_read on public.audit_log for select to authenticated using (private.my_role() in ('auditor', 'admin'));
create policy audit_agent_insert on public.audit_log for insert to resolveupi_agent with check (true);

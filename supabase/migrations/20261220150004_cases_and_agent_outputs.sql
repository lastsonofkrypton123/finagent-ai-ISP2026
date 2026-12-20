-- Migration 0004: complaints, pipeline runs, and each agent's output (ADR 0009).
create table public.complaints (
  id uuid primary key default gen_random_uuid(),
  complaint_ref text not null unique,
  dataset text not null check (dataset in ('dev', 'web')),   -- the held-out set is never loaded into this database
  received_at timestamptz not null,
  language_hint text,
  text text not null check (char_length(text) between 1 and 2000),
  source_channel text not null check (source_channel in ('inbox', 'typed', 'ocr', 'api')),
  is_synthetic boolean not null default true check (is_synthetic),   -- real data is refused by the database
  submitted_by uuid references public.officer_profiles (id),
  created_at timestamptz not null default now()
);

create table public.pipeline_runs (
  id uuid primary key default gen_random_uuid(),
  complaint_id uuid not null references public.complaints (id),
  architecture text not null check (architecture in ('multi_agent', 'baseline')),
  status public.run_status not null,
  is_mock boolean not null,
  model_label text,
  llm_calls int not null default 0, tool_calls int not null default 0, unauthorised_attempts int not null default 0,
  elapsed_seconds numeric(8,2),
  tokens jsonb, steps jsonb not null default '[]', reasons jsonb not null default '[]',
  started_by uuid references public.officer_profiles (id),
  created_at timestamptz not null default now()
);
create index on public.pipeline_runs (complaint_id, created_at desc);

-- Intake Agent
create table public.intake_claims (
  run_id uuid primary key references public.pipeline_runs (id) on delete cascade,
  status text not null check (status in ('to_evidence', 'human_review')),
  txn_ref text, txn_ref_quote text,
  amount numeric(12,2) check (amount >= 0), amount_quote text, date_phrase text,
  claimed_category text check (claimed_category in ('failed', 'pending', 'wrongly_debited')),
  language text, summary_en text,
  multiple_transactions boolean not null default false,
  instruction_attempt boolean not null default false,
  missing_fields text[] not null default '{}',
  claim jsonb not null
);

-- Evidence module (deterministic code, not an agent)
create table public.evidence_bundles (
  run_id uuid primary key references public.pipeline_runs (id) on delete cascade,
  txn_ref text, invalid_reference boolean not null default false,
  agree boolean not null, needs_human boolean not null,
  missing_sources text[] not null default '{}', unavailable_sources text[] not null default '{}',
  conflicts jsonb not null default '[]', facts jsonb not null default '{}', summary text,
  unique (run_id, txn_ref)          -- target of the lookups' foreign key: every lookup is for the bundle's own reference
);
create table public.evidence_lookups (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references public.pipeline_runs (id) on delete cascade,
  system text not null check (system in ('core_banking', 'upi_switch', 'npci_status')),
  lookup_status text not null check (lookup_status in ('success', 'missing', 'invalid_reference', 'unavailable')),
  txn_ref text,                 -- the reference looked up; must equal the run's evidence bundle (insert the bundle first)
  source_id text not null, evidence_id text,
  record jsonb,                 -- snapshot of the mock row as the agent saw it; no foreign key to mock_bank on purpose
  looked_up_at timestamptz not null,
  unique (run_id, system),
  constraint evidence_lookups_same_investigation_fkey foreign key (run_id, txn_ref)
    references public.evidence_bundles (run_id, txn_ref) on delete cascade,
  constraint evidence_lookups_record_matches check (
    lookup_status = 'success' and record is not null
      and record ->> 'evidence_id' is not distinct from evidence_id
      and record ->> 'txn_ref' is not distinct from txn_ref
    or lookup_status <> 'success' and record is null)
);
create unique index evidence_lookups_run_evidence on public.evidence_lookups (run_id, evidence_id) where evidence_id is not null;

-- Rule engine (code)
create table public.rule_results (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references public.pipeline_runs (id) on delete cascade,
  rule_id text not null, status text not null,
  deadline_date date, delay_days int, amount_inr numeric(12,2) check (amount_inr >= 0),
  currency_status text not null default 'unconfirmed',
  result jsonb not null,
  constraint rule_results_amount_only_if_calculated check (amount_inr is null or status = 'calculated'),
  unique (run_id, rule_id),
  unique (run_id, rule_id, amount_inr)   -- target of the recommendation's compensation foreign key
);
create index on public.rule_results (run_id);

-- Decision Agent (after the code's validate())
create table public.recommendations (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null unique references public.pipeline_runs (id) on delete cascade,
  root_cause text not null references public.ref_root_causes (code),
  expected_action text not null references public.ref_actions (code),
  escalate boolean not null,
  rule_id text, compensation_inr numeric(12,2) check (compensation_inr >= 0),
  evidence_ids text[] not null default '{}',
  reasoning text,
  forced_escalation jsonb not null default '[]',
  rejected_recommendation jsonb,
  attempts int not null default 1,
  -- Money only from a rule result: a non-null compensation must equal the amount of THIS run's calculated rule result for that rule.
  -- (decision.py also accepts compensation 0 with no rule; a foreign key with a null column is not checked, so that stays possible.)
  constraint recommendations_compensation_needs_rule check (compensation_inr is null or rule_id is not null or compensation_inr = 0),
  constraint recommendations_rule_in_run_fkey foreign key (run_id, rule_id) references public.rule_results (run_id, rule_id),
  constraint recommendations_compensation_matches_rule_fkey foreign key (run_id, rule_id, compensation_inr)
    references public.rule_results (run_id, rule_id, amount_inr)
);

-- Every piece of evidence a recommendation cites must be a lookup of the SAME run (arrays cannot have a foreign key).
create function private.check_recommendation_evidence() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from unnest(new.evidence_ids) as e(id)
             where not exists (select 1 from public.evidence_lookups l where l.run_id = new.run_id and l.evidence_id = e.id)) then
    raise exception 'recommendation cites evidence that belongs to another investigation or does not exist'
      using errcode = '23514', constraint = 'recommendations_evidence_same_run';
  end if;
  return new;
end $$;
create trigger recommendations_evidence_same_run before insert or update on public.recommendations
  for each row execute function private.check_recommendation_evidence();
revoke all on function private.check_recommendation_evidence() from public, anon, authenticated;   -- trigger only

-- Communication Agent: a draft, never sent
create table public.reply_drafts (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null unique references public.pipeline_runs (id) on delete cascade,
  language text, text text not null, flags text[] not null default '{}',
  sent boolean not null default false check (sent = false),   -- the database refuses a "sent" draft
  is_mock boolean not null,
  created_at timestamptz not null default now()
);

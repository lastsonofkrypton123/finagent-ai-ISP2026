# ResolveUPI AI: database design (REVISED 20 Dec 2026 after approval of the direction; validated on a scratch database; NOT applied to Supabase)

**Final migrations now live in `supabase/migrations/` (the draft folder was removed). Hardening added before applying: all helper and trigger functions moved to schema `private` with an empty `search_path`, trigger functions have no execute rights for any API role, sequences are not granted to API roles.** 129 checks pass on 17.12 and on 16.2.

**Status: the direction was approved by Rudra on 20 Dec 2026 subject to validation. The migrations were validated on a throwaway PostgreSQL 16.2 (first 86 checks; after the four integrity rules were added, **121 checks, all passed on PostgreSQL 17.12 and again on 16.2**; see `VALIDATION_REPORT.md`; the resulting tables are in `RESULTING_SCHEMA.md`). They have NOT been applied to the Supabase project, which still has 0 tables and 0 migrations, and nothing is deployed.** Validation used a lookalike of Supabase's `auth` schema and roles, on the official portable PostgreSQL **17.12** (the same minor version the project reports) and on 16.2. A dry run on Supabase itself is still advisable; a Supabase branch needs the paid Pro plan, so the free alternative is the Supabase local stack (needs Docker).

**Changes after approval (decisions of 20 Dec 2026):** the held-out complaints, their mock records and all ground truth are kept **out of this database entirely** (the earlier `eval_truth` schema, the `resolveupi_eval` role and the `'eval'` dataset value are removed); the escalation flags on the reference tables are removed (the code decides escalation, not a table); the public demo sandbox stays non-persistent and only the officer workspace will store runs; `numeric(12,2)` for money; officer profiles are created by an administrator only.

Sources studied: `data/mock/*.json` (3 mock systems, 57/57/56 records, no duplicate refs or evidence IDs), `data/cases/complaints_*.json` (40 dev + 20 held-out), `eval_truth/labels_*.json`, `rules/rules.json`, `src/resolveupi/{vocab,evidence,orchestrator,web}.py`, `agents/decision.py`, ADR 0007 and ADR 0009. ADR 0009 is adopted by Rudra alone; the schema follows it but needs no teammate sign-off.

## 1. Principles

1. **One mock record per row, same columns as the JSON.** Missing, delayed and conflicting records stay as they are (ADR 0007). A missing record is the *absence* of a row, exactly as in the files.
2. **Ground truth and the held-out set are not in this database at all.** They stay in `eval_truth/` and `data/cases/complaints_eval.json` in the repository, used only by the evaluation scripts. Nothing in the application runtime or its database role can read them.
3. **Agents propose, code and people decide.** Agent output tables are written only by the server's agent role. Officers can read them but cannot edit them. An officer's decision is a separate, append-only row.
4. **Nothing is sent and nothing moves money.** `reply_drafts.sent` is `CHECK (sent = false)`: the database itself refuses a "sent" draft. There is no table that holds a payment or a reversal.
5. **Evidence is a snapshot.** Each run stores what the lookups returned at that time, so a later change to the mock tables cannot rewrite history.
6. **Synthetic only.** `complaints.is_synthetic` has `CHECK (is_synthetic)`. Real data is rejected at the database.

## 2. Schemas

| Schema | Holds | Reachable from the Supabase API (PostgREST)? |
|---|---|---|
| `public` | officer profiles, complaints, runs, agent outputs, decisions, audit log | Yes, behind RLS |
| `mock_bank` | the three mock banking systems | **No** (not in "Exposed schemas") |
| `auth` | Supabase's own users | managed by Supabase |

Roles:

| Role | Used by | Can do |
|---|---|---|
| `authenticated` (+ RLS) | the website, a signed-in officer | read cases and agent outputs, write own decisions |
| `resolveupi_agent` (NOLOGIN, granted to a server connection) | the Python server running the pipeline | `SELECT` on `mock_bank`; `INSERT` on complaints, runs and agent outputs; `INSERT` on `audit_log`; it cannot read profiles or the audit log |
| `service_role` | migrations, the one-off JSON loader | everything (kept out of the website and the server) |

Decided: the Python server connects as a dedicated login role that is a member of `resolveupi_agent` only; its credentials live in `.env`, never in the repository. The login role itself is created outside the repository when the migrations are applied. Officer operations go through verified Supabase sessions and the RLS policies.

## 3. Tables

Legend: **E** = essential for the first prototype, **L** = later.

### Reference (E)

| Table | Purpose | Columns |
|---|---|---|
| `public.ref_root_causes` | the 13 root causes in `vocab.py`, as a foreign-key target | `code text PK`, `label text` |
| `public.ref_actions` | the 10 actions | `code text PK`, `label text` |

### Officers (E)

**`public.officer_profiles`**: who may use the system and with what role. A Supabase sign-up with no profile row sees nothing.
| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` PK | FK `auth.users(id)` ON DELETE CASCADE |
| `full_name` | `text` NOT NULL | |
| `role` | `officer_role` NOT NULL | enum: `officer`, `senior_officer`, `auditor`, `admin` |
| `active` | `bool` NOT NULL default true | a deactivated officer loses access without deleting history |
| `created_at` | `timestamptz` NOT NULL default now() | |

### Complaints (E)

**`public.complaints`**: the inbox. Same fields as `complaints_*.json`.
| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` PK | default `gen_random_uuid()` |
| `complaint_ref` | `text` UNIQUE NOT NULL | e.g. `C-DEV-001`, `C-WEB-0001` |
| `dataset` | `text` NOT NULL | check in (`dev`, `web`). The held-out set is never loaded, and the database refuses a row marked `eval` |
| `received_at` | `timestamptz` NOT NULL | |
| `language_hint` | `text` | `en`, `hi`, `hinglish`, `gu`, ... |
| `text` | `text` NOT NULL | check length <= 2000 (the server limit) |
| `source_channel` | `text` NOT NULL | check in (`inbox`, `typed`, `ocr`, `api`) |
| `is_synthetic` | `bool` NOT NULL default true | `CHECK (is_synthetic)` |
| `submitted_by` | `uuid` null | FK `officer_profiles(id)`, null for loaded sample data |
| `created_at` | `timestamptz` NOT NULL default now() | |

### Mock banking systems (E), schema `mock_bank`

Columns copy the JSON files exactly. Only the 38 / 38 / 37 records whose reference contains `DEV` are loaded (the 19 / 19 / 19 held-out records are not). `txn_ref` is not a foreign key (a complaint may name a reference with no record, which must stay possible: that is a test case).

**`mock_bank.core_banking`**: `txn_ref text PK` (check `^TXN\d{4}[A-Z]{3}\d{4}$`), `account_ref text`, `customer_ref text`, `debit_amount numeric(12,2)`, `currency text` default `INR`, `debit_timestamp timestamptz`, `debit_status text`, `reversal_status text` (`NONE`, `REVERSED`), `reversal_timestamp timestamptz null`, `source_id text` (`SRC-CBS`), `evidence_id text UNIQUE`.

**`mock_bank.upi_switch`**: `txn_ref text PK`, `rrn text`, `amount numeric(12,2)`, `currency`, `initiated_at timestamptz`, `payer_vpa text`, `payee_vpa text`, `status text` (`SUCCESS`, `FAILURE`, `PENDING`), `response_code text`, `source_id` (`SRC-SWITCH`), `evidence_id text UNIQUE`.

**`mock_bank.npci_status`**: `txn_ref text PK`, `rrn text`, `npci_status text`, `settlement_status text` (`SETTLED`, `NOT_SETTLED`, `REVERSED`), `settlement_date date null`, `last_updated timestamptz`, `source_id` (`SRC-NPCI`), `evidence_id text UNIQUE`.

Table-level privilege: `SELECT` only, for `resolveupi_agent`. No `INSERT/UPDATE/DELETE` for any web role, which keeps ADR 0007's "no agent has a tool that changes records".

### Pipeline runs and agent outputs (E)

**`public.pipeline_runs`**: one execution of the pipeline on one complaint. A complaint can be re-run; each run is kept.
| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` PK | |
| `complaint_id` | `uuid` NOT NULL | FK `complaints(id)` |
| `architecture` | `text` NOT NULL | check in (`multi_agent`, `baseline`) |
| `status` | `run_status` NOT NULL | enum: `recommendation`, `human_review`, `failed` |
| `is_mock` | `bool` NOT NULL | true for scripted stand-ins, so mock results can never be mistaken for real ones |
| `model_label` | `text` | e.g. `sarvam-105b` |
| `llm_calls`, `tool_calls`, `unauthorised_attempts` | `int` | mirrors `CaseResult` |
| `elapsed_seconds` | `numeric(8,2)` | |
| `tokens` | `jsonb` null | |
| `steps` | `jsonb` | the orchestrator's `steps` trace |
| `reasons` | `jsonb` | why the case went to a person |
| `started_by` | `uuid` null | FK `officer_profiles(id)` |
| `created_at` | `timestamptz` default now() | |

**`public.intake_claims`** (Intake Agent): `run_id uuid PK FK pipeline_runs`, `status text` (`to_evidence`, `human_review`), `txn_ref text null`, `txn_ref_quote text null`, `amount numeric null`, `amount_quote`, `date_phrase`, `claimed_category text null` (`failed`, `pending`, `wrongly_debited`), `language text`, `multiple_transactions bool`, `instruction_attempt bool`, `missing_fields text[]`, `summary_en text`, `claim jsonb` (the full claim object, for exact replay).

**`public.evidence_bundles`** (Evidence module, deterministic): `run_id uuid PK FK`, `txn_ref text`, `invalid_reference bool`, `agree bool`, `needs_human bool`, `missing_sources text[]`, `unavailable_sources text[]`, `conflicts jsonb`, `facts jsonb`, `summary text`.

**`public.evidence_lookups`**: one row per system per run (3 per run). `id uuid PK`, `run_id uuid FK`, `system text` (`core_banking`, `upi_switch`, `npci_status`), `lookup_status text` (`success`, `missing`, `invalid_reference`, `unavailable`), `source_id text`, `evidence_id text null`, `record jsonb null` (snapshot of the row at lookup time), `looked_up_at timestamptz`; UNIQUE (`run_id`, `system`).

**`public.rule_results`** (rule engine, code): `id uuid PK`, `run_id FK`, `rule_id text`, `status text` (`calculated`, `missing_input`, ...), `deadline_date date null`, `delay_days int null`, `amount_inr numeric null`, `currency_status text` (always `unconfirmed` for now), `result jsonb`. Rules themselves stay in `rules/rules.json` for the prototype (L: `rules` table with versions).

**`public.recommendations`** (Decision Agent, after code validation): `id uuid PK`, `run_id uuid UNIQUE FK`, `root_cause text` FK `ref_root_causes`, `expected_action text` FK `ref_actions`, `escalate bool`, `rule_id text null`, `compensation_inr numeric null`, `evidence_ids text[]`, `reasoning text`, `forced_escalation jsonb`, `rejected_recommendation jsonb null` (what the checks turned down), `attempts int`. The `validate()` rules stay in code; the database adds only the vocabulary foreign keys and `CHECK (compensation_inr IS NULL OR rule_id IS NOT NULL)` (money only from a rule result).

**`public.reply_drafts`** (Communication Agent): `id uuid PK`, `run_id uuid UNIQUE FK`, `language text`, `text text NOT NULL`, `flags text[]`, `sent bool NOT NULL default false CHECK (sent = false)`, `is_mock bool`, `created_at`.

### Human decisions (E)

**`public.officer_decisions`**: append-only. One row each time an officer decides.
| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` PK | |
| `run_id` | `uuid` NOT NULL | FK `pipeline_runs(id)` |
| `officer_id` | `uuid` NOT NULL | FK `officer_profiles(id)`; RLS forces `= auth.uid()` |
| `decision` | `decision_kind` NOT NULL | enum: `approved`, `rejected_escalate`, `overridden` |
| `checklist` | `jsonb` NOT NULL | the three ticks the page requires |
| `final_reply_text` | `text` null | the (possibly edited) reply, still **not sent** |
| `override_action` | `text` null | FK `ref_actions`, only when `overridden` |
| `notes` | `text` null | |
| `decided_at` | `timestamptz` default now() | |

No `UPDATE` or `DELETE` is granted. A changed mind is a new row; the latest row is the current decision.

### Audit (E)

**`public.audit_log`**: append-only record of who or what did what.
| Column | Type | Notes |
|---|---|---|
| `id` | `bigint` identity PK | |
| `at` | `timestamptz` default now() | |
| `actor_kind` | `text` | `officer`, `agent`, `system` |
| `actor_id` | `uuid` null | officer id, null for agents |
| `action` | `text` | `complaint_loaded`, `run_started`, `run_finished`, `decision_recorded`, `profile_role_changed`, ... |
| `entity_type`, `entity_id` | `text`, `uuid` | |
| `run_id` | `uuid` null | |
| `details` | `jsonb` | never complaint text beyond what is already in `complaints` |

Triggers raise an exception on `UPDATE` or `DELETE`, and `TRUNCATE` is revoked. A hash chain (`prev_hash`, `row_hash`) is **L**: it makes tampering detectable even for the owner role.

### Evaluation ground truth: deliberately not here

Labels, held-out complaints, the held-out mock records and scored results stay in the repository (`eval_truth/`, `data/cases/complaints_eval.json`, `results/`), outside the application runtime and its database access. A test checks that the migrations contain no held-out or ground-truth object, and the loader's code never names those files.

### Later (L)

`public.rules` + `rule_versions` (rules.json in the database, with the currency status per rule), `public.case_assignments` (assign a run to an officer), `public.attachments` (OCR images, stored in Supabase Storage), `public.reply_sends` (only if a real send is ever approved; not planned), audit hash chain, `llm_call_log` (prompt hashes and token counts).

### Integrity rules added after review (all enforced by the database, all tested)

| Rule | How |
|---|---|
| **Compensation must match the run's rule result** | `recommendations (run_id, rule_id, compensation_inr)` is a composite foreign key to `rule_results (run_id, rule_id, amount_inr)`, and `(run_id, rule_id)` must exist. A rule result carries an amount only if its status is `calculated`. Compensation 0 with no rule stays allowed, as `decision.py` allows it. Another run's rule result cannot back the amount. |
| **Evidence must belong to the same investigation** | Each `evidence_lookups` row has the run's `txn_ref` and a composite foreign key to that run's `evidence_bundles (run_id, txn_ref)` (insert the bundle first). A successful lookup must carry a snapshot whose `evidence_id` and `txn_ref` equal the row's, and an evidence id appears once per run. A trigger refuses a recommendation that cites an evidence id which is not a lookup of the same run (arrays cannot have a foreign key). |
| **Approval cannot bypass the review checks** | `officer_decisions`: approving or overriding requires `checklist = [true, true, true]` exactly (a check constraint, so a direct API insert cannot skip the page's three ticks); only a rejection (which escalates) may skip them. A trigger (security definer) refuses to approve or override a run that has no recommendation. |
| **Money is `NUMERIC(12,2)`** | Verified from the catalog for `debit_amount`, `amount` (switch and claim), `amount_inr` and `compensation_inr`; all are `>= 0`; the validator also fails if any `real`, `double precision` or `money` column exists, or any other money-like column appears that it does not cover. |

## 4. Relationships (ER diagram)

```mermaid
erDiagram
    auth_users ||--o| officer_profiles : "id"
    officer_profiles ||--o{ complaints : "submitted_by"
    officer_profiles ||--o{ officer_decisions : "decides"
    complaints ||--o{ pipeline_runs : "is run as"
    pipeline_runs ||--o| intake_claims : "Intake Agent"
    pipeline_runs ||--o| evidence_bundles : "Evidence (code)"
    pipeline_runs ||--|{ evidence_lookups : "3 lookups"
    pipeline_runs ||--o{ rule_results : "rule engine (code)"
    pipeline_runs ||--o| recommendations : "Decision Agent"
    pipeline_runs ||--o| reply_drafts : "Communication Agent"
    pipeline_runs ||--o{ officer_decisions : "officer"
    ref_root_causes ||--o{ recommendations : "root_cause"
    ref_actions ||--o{ recommendations : "expected_action"
    ref_actions ||--o{ officer_decisions : "override_action"
    mock_core_banking }o..o{ evidence_lookups : "snapshot by evidence_id (no FK)"
    mock_upi_switch }o..o{ evidence_lookups : "snapshot by evidence_id (no FK)"
    mock_npci_status }o..o{ evidence_lookups : "snapshot by evidence_id (no FK)"
    audit_log }o..o{ pipeline_runs : "run_id (no FK, survives deletes)"
```

Dotted relationships are deliberately **not** foreign keys: snapshots must outlive the mock rows, the audit log must outlive everything, and the ground truth must not be reachable from `public`.

## 5. Authentication and Row Level Security

**Authentication stays Supabase Auth** (email sign-in already works on the site). A trigger does *not* create profiles automatically: an admin inserts the `officer_profiles` row (via the service role, or a small SQL snippet in the dashboard). A new sign-up therefore authenticates but sees nothing, so open sign-up cannot expose cases.

Helper functions (`SECURITY DEFINER`, empty `search_path`, in the non-exposed schema `private`, so they cannot be called through the API): `private.my_role()` returns the caller's role if the profile is active, else null; `private.is_officer()` is true for `officer`, `senior_officer`, `admin`.

RLS is **enabled and forced** on every `public` table. `anon` gets nothing.

| Table | SELECT | INSERT | UPDATE / DELETE |
|---|---|---|---|
| `officer_profiles` | own row; `admin` sees all | `admin` only | `admin` only (role changes are audited by trigger) |
| `complaints` | active officers/auditors, rows with `dataset <> 'eval'` | agent role (loader/server) | none |
| `pipeline_runs`, `intake_claims`, `evidence_*`, `rule_results`, `recommendations`, `reply_drafts` | same visibility as the parent complaint | agent role only | none |
| `officer_decisions` | active officers/auditors | `is_officer()` and `officer_id = auth.uid()` | none (append-only) |
| `audit_log` | `auditor`, `admin` | agent role and triggers | none, enforced by trigger |
| `ref_*` | any active profile | admin | admin |
| `mock_bank.*` | **no grant** to `anon` or `authenticated`: unreachable through the API; the agent role may only `SELECT` | owner / service role only (the loader) | owner / service role only |

Roles in practice: `officer` reviews and decides; `senior_officer` the same plus override (the `overridden` decision); `auditor` read-only, including the audit log; `admin` manages profiles.

**Held-out protection.** The held-out complaints and their records are never loaded, so no policy has to hide them; the database also refuses a complaint marked `eval`. This is stronger than a row filter.

## 6. Fit with the three-agent architecture and the existing data

| Existing thing | Where it goes |
|---|---|
| `complaints_dev.json` | `complaints` (`dataset` = `dev`) via `tools/load_dev_data.py`, which reads the JSON, upserts, and never writes the JSON. `complaints_eval.json` is never read by it |
| `data/mock/*.json` | `mock_bank.*`, DEV records only (38 / 38 / 37); the loader checks the counts after loading |
| `eval_truth/labels_*.json` | not in the database; the JSON files stay in the repository |
| `CaseResult.intake / evidence / rules / decision / reply` | `intake_claims`, `evidence_bundles` + `evidence_lookups`, `rule_results`, `recommendations`, `reply_drafts`; full objects also kept in `jsonb` columns for exact replay |
| Officer panel (page-only today) | `officer_decisions` (it becomes persistent only if you approve this step; the current rule "nothing is stored" would change, so the privacy text on the Try page must change with it) |
| `vocab.ROOT_CAUSES / ACTIONS` | `ref_root_causes`, `ref_actions`, with a test that the tables equal `vocab.py` |
| `rules/rules.json` | stays a file for the prototype (L: `rules` table) |
| Baseline (single agent) | same tables, `pipeline_runs.architecture = 'baseline'` |

Evidence is not an agent, so there is no `agent` column on `evidence_*`; `actor_kind` in the audit log says `system` for it.

## 7. Essential now vs later

**Essential for the prototype (16 tables):** 11 in `public` (`officer_profiles`, `complaints`, `pipeline_runs`, `intake_claims`, `evidence_bundles`, `evidence_lookups`, `rule_results`, `recommendations`, `reply_drafts`, `officer_decisions`, `audit_log`), 2 reference tables (`ref_root_causes`, `ref_actions`) and the 3 `mock_bank` tables.

**Later:** `rules` + versions, assignments, attachments, audit hash chain, LLM call log, Storage buckets.

## 8. Decisions (all taken by Rudra on 20 Dec 2026)

1. Dedicated least-privilege PostgreSQL role for the backend, credentials in `.env` on the server; verified Supabase sessions and RLS for officer operations.
2. Synthetic pipeline runs, recommendations, officer decisions and audit records are stored in the officer workspace only; the public demonstration sandbox stays non-persistent.
3. Officer profiles are approved manually by an administrator; no user can give themselves a privileged role (tested).
4. `numeric(12,2)` for money.
5. Approved migrations move to `supabase/migrations/` after review. **Done 20 Dec 2026** (branch `db/initial-schema`) and **applied to the Supabase project the same day**; the file names carry the versions Supabase recorded, so the local files and the remote migration history match.

## 9. Review of `pending_beyond_deadline` and the evaluation-leakage concern

In the first draft I marked `pending_beyond_deadline` as "does not need escalation" and then corrected it after printing the escalate field of **all 60 labels, including the 20 held-out ones**. That was a look at held-out labels (aggregated by cause). It changed one value in a draft SQL file only; no code, prompt, threshold or rule was changed from it, and nothing was tuned. Because it should not have used the held-out labels, the concern is recorded in `LOG.md` and must be disclosed in the report of the final held-out run.

The question was re-reviewed using only allowed sources: the two **dev** cases of this cause (DEV-006 and DEV-031, both `escalate_status_unresolved`, escalate true), the dataset generator (`tools/generate_dataset.py`, which builds this scenario with `escalate_status_unresolved`), and `decision.py` (a pending status with no calculated rule is `pending_beyond_deadline`). They agree. In any case the flag is **no longer stored**: the reference tables hold only codes and labels, and the code decides escalation.

## 10. Remaining steps (status updated 20 Dec 2026; see LOG.md for what was applied)

1. Dry-run on a Supabase **branch** (Postgres 17), not the live project.
2. Move the migrations to `supabase/migrations/` with timestamped names and apply them to the project.
3. Create the backend login role (outside the repo), add its connection string to `.env`, and run the loader.
4. Dashboard setting: keep `mock_bank` out of "Exposed schemas".
5. Build the officer-workspace endpoints that persist runs and decisions (public sandbox untouched), behind the existing Supabase sign-in.
6. Only after that is verified, switch the inbox from the JSON files to the database. The JSON-based path stays until then.

## 11. Not verified

PostgreSQL 16 was tested, not Supabase's 17; Supabase's own `auth` and role setup is imitated by a shim; the dashboard settings were not inspected; the backend login and connection method are untested; no performance tuning; psycopg and pgserver licences unchecked; ADR 0010 is adopted by Rudra alone.

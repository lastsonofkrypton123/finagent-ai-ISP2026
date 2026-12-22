# Migration and deployment sequence for the role policy (ADR 0011)

**Status (22 Dec 2026): steps 0 to 4 are done; migration 0007 is live and PR 79 is merged (`891b0a7`). Tier 2 (step 5) and the clean-up (step 6) have not started**; each needs the owner's approval.

## Why the order is safe (audit entries are never doubled and never missing)
The web server used to write the `officer_decision_*` audit entry itself, after the decision. Migration 0007 makes the database write it in the same transaction, and adds a guard that ignores the same entry when it is inserted by the backend login (a member of `resolveupi_agent`). So, for one decision:

| Database | Server version | Audit entries |
|---|---|---|
| before 0007 | old or new (both still write their own) | 1 (the server's) |
| after 0007 | old or new | 1 (the database's; the server's copy is ignored) |

Either order of "apply the migration" and "deploy the server" is therefore safe for the audit log. Tested by cells T1 and T2 in `tools/rls_matrix.py` (one entry whether or not the backend also writes; other backend entries kept). The new server keeps its audit call on purpose until the clean-up step.

## Applied: 22 Dec 2026 (version `20261222095204`)
* Preflight repeated just before (09:49 UTC): same 58 definitions, earlier rows unchanged (two new investigation audit entries, ids 80 and 81).
* After: 65 definitions, identical to a scratch database with 0007; constraint validated; both triggers enabled; new functions not executable by `anon`; all 9 new or replaced objects from one transaction; table grants and agent role members unchanged; `officer_decisions` 5, `audit_log` 34, `officer_profiles` 1, contents unchanged; security advisor unchanged.
* Backup: the owner exported the three tables as CSV (5, 34 and 1 rows) to a folder outside the repository.
* Later the same day: two approvals were recorded, each with exactly one database-written audit entry. No override yet, so the justification in the audit entry has not been exercised on live.

## Read-only preflight result (22 Dec 2026, 08:55 UTC; nothing was modified)
| Check | Live result |
|---|---|
| Migrations applied | 1 to 6 only (`20261220093618` to `20261220093723`) |
| Server / encoding | PostgreSQL 17.12, UTF8 |
| Policies, check constraints, triggers, private functions | 58 objects, **identical** (one combined hash) to a scratch database built from migrations 1 to 6, so the rollback below restores what is live |
| Override decisions | 0 (the new constraint cannot fail an existing row) |
| `postgres` has `bypassrls` | yes |
| Members of `resolveupi_agent` | `postgres`, `resolveupi_backend` (the guard only drops direct inserts, never the database's own entry) |
| New blank filter evaluated by SELECT | 12 tabs, newlines, NBSPs and zero-width spaces count as 0 |
| Decisions without exactly one audit entry | 0 of 5 |
| Security advisor | one existing warning: leaked password protection disabled |

Row fingerprints before the migration (count, md5 of the rows; the migration must not change them):
* `officer_decisions`: 5, `b74684875be8eb9f9effbcb3de8428bd`
* `audit_log`: 32 (highest id 79), `c8b13cad535c8f30814881a874a919f4` (grows if anyone uses the site; compare rows with `id <= 79`)
* `officer_profiles`: 1, `1bd66dca42d3cb66ffe1a9e1cce7dd0e`

## Backup
The Supabase organisation is on the **free plan, which has no automatic backups and no point-in-time recovery** (Supabase recommends exporting the data yourself). At the time of the preflight no backup had been taken (see *Applied* above). The migration changes no rows, and the rollback restores the definitions, so a backup only protects against something unforeseen. Before step 2, the owner exports `officer_decisions`, `audit_log` and `officer_profiles` as CSV from the dashboard's Table Editor to a folder outside the repository. A full logical dump would need the Supabase CLI or `pg_dump` 17 and the database password; neither tool is installed (the bundled `pg_dump` is version 16 and cannot dump a 17 server).

## Recommended order (after approval)
**0. Before anything.** CI green on the PR; owner has seen the Vercel preview. Note the time (`select now()`) as the cutover time.
**1. Read-only pre-flight on the live database** (these were true on 22 Dec 2026, re-check): no row in `officer_decisions` with `decision = 'overridden'` (the new check would not matter for old rows anyway); `postgres` has `bypassrls`; `resolveupi_backend` is a member of `resolveupi_agent`; the migration list shows migrations 1 to 6 only.
**2. Apply migration 0007** to the live project, as one migration (whether the tool wraps it in one transaction is not verified; the rollback below also works from any partly applied state). Then rename the file to the version Supabase records (as done for migrations 1 to 6) in a follow-up commit.
**3. Verify (read-only).** Policies `decisions_insert` and `audit_read` have the new text; constraint `officer_decisions_override_needs_reason`, triggers `officer_decisions_audit` and `audit_log_skip_backend_decision_audit` exist; functions are in schema `private`; security advisor shows nothing new. Then, for decisions after the cutover time, each must have exactly one audit row with `details->>'decision_id' = decision.id`, and no audit row with an `officer_decision_%` action lacking `source = database`.
**4. Merge the PR** (production deploys from `main`). Verify `/api/health`, `/api/me` returns 401 signed out, the site loads, the officer panel shows role-specific buttons for the admin account.
**5. Tier 2** (live smoke test with dedicated accounts): only with the owner's separate approval, as proposed in `RBAC_AUDIT_2026-12-22.md`.
**6. Later clean-up (separate PR and migration 0008).** Remove the server's own decision audit call, then drop the guard trigger `audit_log_skip_backend_decision_audit` and its function. Do this only when no deployment that still writes decision audit entries can reach the database; old preview deployments share the database, so check them first. If the guard were dropped while such a deployment is live, its copies would create duplicates.

If the order is reversed (deploy first, migrate second) nothing is lost: until step 2 the server's own entry is the only one, and officers can still approve escalated cases because the database does not yet stop them.

## Rollback (one transaction; only if the migration must be undone)
The guard goes first, in the same transaction as the audit trigger, so there is no moment with neither entry (the server then writes its own again). Audit rows already written by the trigger stay (the log is append-only).

```sql
begin;
drop trigger if exists audit_log_skip_backend_decision_audit on public.audit_log;
drop trigger if exists officer_decisions_audit on public.officer_decisions;
drop function if exists private.skip_backend_decision_audit();
drop function if exists private.audit_officer_decision();

drop policy if exists audit_read on public.audit_log;
create policy audit_read on public.audit_log for select to authenticated using (private.my_role() in ('auditor', 'admin'));
drop function if exists private.i_decided(uuid);

drop policy if exists decisions_insert on public.officer_decisions;
create policy decisions_insert on public.officer_decisions for insert to authenticated
  with check (private.is_officer() and officer_id = auth.uid() and private.run_visible(run_id)
              and (decision <> 'overridden' or private.my_role() in ('senior_officer', 'admin')));
drop function if exists private.run_is_escalated(uuid);
alter table public.officer_decisions drop constraint if exists officer_decisions_override_needs_reason;
commit;
```
Rolling back the page and server alone needs no database change. The new server also works without the migration.

## What can still go wrong
* An old preview deployment that shares the database keeps writing its audit copy: harmless while the guard exists (the copy is ignored), a source of duplicates if the guard is removed too early (step 6).
* Officers on an old page who open an escalated case will get a clear refusal from the database after step 2; the new page shows "Refer to senior officer" instead.
* The audit trigger and the guard were tested on PostgreSQL 16 with a stand-in for Supabase's auth; step 3 is the first check on the real service.

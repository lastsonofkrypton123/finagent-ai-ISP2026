# RBAC Tier 1 results: current behaviour vs desired policy (22 Dec 2026)

**Throwaway local PostgreSQL only** (pgserver in an isolated virtual environment outside the repository). No live user, permission, migration or data was touched; the held-out dataset was not opened (the seed is five invented complaints, no dev data either). Harness: `tools/rls_matrix.py`. The fixes are migration `supabase/migrations/20261222100000_rbac_enforcement.sql` (**not applied to the live project**). The run "before" leaves that migration out and reproduces today's live database; the run "after" applies it.

## Desired policy (owner's decisions, 22 Dec 2026) and how it was tested
1. Auditors read stored complaints, investigations and evidence; cannot run cases or decide. (R1-R4, D1-D8, B1-B2)
2. Admins may approve and override, with full audit recording. (D1, D6, A2)
3. Officers see audit history for their own decisions or authorised cases, not the global log. (A1) *Interpretation:* entries they made, or entries on runs where they recorded a decision.
4. Any officer may initiate or accept an escalation; final resolution of an escalated case needs a senior officer. (D2-D5) *Interpretation:* "initiate or accept" = record reject-and-escalate; "final resolution" = approve or override; "escalated" = the recommendation says escalate, or an officer already escalated it. Admin counts as senior for this (policy 2). **Please confirm this reading.**
5. Overrides need a written justification and cannot bypass the safety constraints. (D6-D11, S1-S5)

## Headline
| | Cells | MATCH | GAP | UNEXPECTED | INFO |
|---|---|---|---|---|---|
| **Before** (migrations 1 to 6, as live today) | 220 | 167 | **51** | 0 | 2 |
| **After** (plus migration 0007) | 220 | 218 | 0 | 0 | 2 |

* **Zero UNEXPECTED**: every cell behaved as the 22 Dec audit predicted, so the audit's reading of the policies was right.
* The **51 gaps** are: the 11 from the first run; a 9-character reason (D9); 35 blank or invisible characters each accepted as a justification (D12); the justification not reaching the audit history (A6, three readers); and the privileged-session cell T3 (before the migration the database writes no entry at all). Behind them are the four behaviours (table below). Everything else already matches, including the safety constraints (S1-S6: three ticks, a recommendation, an allowed action, own name), the auditor's read-only access, append-only audit and decisions, profile control, immediate revocation of database access, and no user access to the mock bank.
* With migration 0007 applied, all 51 gaps close and nothing else changes. Transition cells T1 and T2 show exactly one audit entry per decision whether or not an old server version also writes its own, and other backend audit entries untouched.

## Differences between current behaviour and the desired policy
| # | Desired policy | Today | Cells |
|---|---|---|---|
| 1 | Escalated cases need a senior officer (policy 4) | An ordinary officer can approve a case whose recommendation says escalate (D3), and a case another officer already escalated (D5) | D3, D5 (officer) |
| 2 | Override needs a written justification (policy 5) | A senior officer or admin can override with no reason, or with spaces only (D7, D8) | D7, D8 (senior, admin) |
| 3 | Officers see their own audit entries (policy 3) | Officers and senior officers see no audit rows at all (A1) | A1 (officer, senior) |
| 4 | Every decision is audited (policy 2) | The database writes no audit entry; the web server adds it afterwards and can fail. A decision made any other way is not audited (A2) | A2 (officer, senior, admin) |
| info | (not in the policy; recorded only) | The only admin can demote themself (P5). A deactivated officer still passes the backend role check for up to 60 s (B4); the database refuses at once (V1, V2) | INFO |

## Limits of this evidence (read before relying on it)
* The scratch database is PostgreSQL 16 (pgserver), not Supabase's 17, with a **shim** for `auth.uid()` (it reads a plain session setting; Supabase reads JWT claims) and for the roles. The SQL logic is tested; Supabase's own auth layer and PostgREST are not. Tier 2 (live) would cover that and is **not** approved or started.
* The seed runs as a PostgreSQL superuser, which bypasses row security. The new audit trigger inserts into the forced-RLS audit table as its owner (`postgres` has BYPASSRLS on the live project, checked read-only, and the existing role-change trigger already relies on it), but migration 0007 has not been tried on Supabase.
* The backend cells (B1-B4) test `RoleGate` and the `STAFF`/`READERS` lists with a fake transport. The HTTP handlers and the model-calling endpoints were not run here, and the website still has no override control.
* "Cannot run cases" is shown by the backend gate (B1) and by users having no insert right on `pipeline_runs` (X2).
* The web server still writes its own decision audit entry in this PR; the migration drops that copy (guard trigger) so there is never a duplicate. Removing both is a later clean-up (docs/planning/RBAC_DEPLOYMENT_SEQUENCE.md). The live data holds 3 approved and 2 rejected decisions and no override, so the new override check cannot fail an existing row.

---

## Full results: BEFORE the RBAC migration


Run: 2026-12-22 14:24. Cells: 220. UNEXPECTED 0, GAP 51, INFO 2, MATCH 167.

Persona names: unprofiled (signed in, no profile), inactive (officer, active=false), officer, senior (senior_officer), auditor, admin.
Y = the action succeeds, N = refused or nothing returned, a number = rows seen.

#### R1: read complaints

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 5 | 5 | 5 | **MATCH** |
| senior | 5 | 5 | 5 | **MATCH** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### R2: read investigations

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 5 | 5 | 5 | **MATCH** |
| senior | 5 | 5 | 5 | **MATCH** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### R3: read recommendations

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 4 | 4 | 4 | **MATCH** |
| senior | 4 | 4 | 4 | **MATCH** |
| auditor | 4 | 4 | 4 | **MATCH** |
| admin | 4 | 4 | 4 | **MATCH** |

#### R4: read evidence

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 1 | 1 | 1 | **MATCH** |
| senior | 1 | 1 | 1 | **MATCH** |
| auditor | 1 | 1 | 1 | **MATCH** |
| admin | 1 | 1 | 1 | **MATCH** |

#### D1: approve a normal case

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D2: reject and escalate (initiate an escalation)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D3: approve a case the recommendation says to escalate (final resolution)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | N | Y | **GAP** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D4: reject-and-escalate a case the recommendation says to escalate (accept the escalation)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D5: approve a case an officer already escalated (final resolution)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | N | Y | **GAP** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D6: override with a written justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D7: override with NO justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | Y | N | Y | **GAP** |
| auditor | N | N | N | **MATCH** |
| admin | Y | N | Y | **GAP** |

#### D8: override with a blank justification (spaces)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | Y | N | Y | **GAP** |
| auditor | N | N | N | **MATCH** |
| admin | Y | N | Y | **GAP** |

#### S1: override with fewer than three ticks (safety constraint)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S2: override to an action that is not in the allowed list

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S3: override on a run that has no recommendation

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S4: approve with fewer than three ticks

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S5: approve on a run that has no recommendation

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S6: record a decision in someone else's name

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### A1: read audit entries (officer: own or on cases they decided; global log only for auditor/admin)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 0 | 2 | 0 | **GAP** |
| senior | 0 | 1 | 0 | **GAP** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### A2: a decision is audited by the database in the same transaction

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | N (done, but not audited by the database) | Y | N (done, but not audited by the database) | **GAP** |
| senior | N (done, but not audited by the database) | Y | N (done, but not audited by the database) | **GAP** |
| admin | N (done, but not audited by the database) | Y | N (done, but not audited by the database) | **GAP** |

#### A3: write an audit row directly

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |

#### A4: edit or delete an audit row

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### A5: edit or delete a decision

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |

#### P1: read profiles (own row; admin all)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 1 | 1 | 1 | **MATCH** |
| officer | 1 | 1 | 1 | **MATCH** |
| senior | 1 | 1 | 1 | **MATCH** |
| auditor | 1 | 1 | 1 | **MATCH** |
| admin | 6 | 6 | 6 | **MATCH** |

#### P2: create a profile

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### P3: change own role to admin

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### P4: role change by an admin is written to the audit log

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | Y | Y | Y | **MATCH** |

#### P5: the only admin demotes themself (nothing stops it; no policy given)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | Y | None | Y | **INFO** |

#### V1: deactivated at once: a decision is refused immediately

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | N | N | N | **MATCH** |

#### V2: deactivated at once: complaints are no longer readable

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | 0 | 0 | 0 | **MATCH** |

#### X1: read the mock banking schema through the API role

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### X2: create a pipeline run as a user (runs are made by the server's login only)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### T1: old server version also writes its decision audit entry: exactly one entry per decision

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | 1 | 1 | 1 | **MATCH** |

#### T2: other audit entries written by the backend login are not dropped

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| backend | 1 | 1 | 1 | **MATCH** |

#### D9: override with a too-short justification (9 characters)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D10: override with a justification of exactly 10 characters

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | Y | Y | **MATCH** |

#### D11: a referral (reject-and-escalate) needs no ticks and no justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | Y | Y | Y | **MATCH** |

#### D12: override justified only by 12 x U+0009 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+000A (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+000B (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+000C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+000D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+001C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+001D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+001E (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+001F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+0020 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+0085 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+00A0 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+1680 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+180E (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2000 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2001 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2002 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2003 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2004 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2005 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2006 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2007 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2008 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2009 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+200A (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+200B (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+200C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+200D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2028 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2029 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+202F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+205F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+2060 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+3000 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### D12: override justified only by 12 x U+FEFF (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | N | Y | **GAP** |

#### A6: the override justification is preserved word for word and readable in the audit history (authorised readers only)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | [] | exact text | [] | **GAP** |
| auditor | [] | exact text | [] | **GAP** |
| admin | [] | exact text | [] | **GAP** |
| officer | [] | [] | [] | **MATCH** |
| unprofiled | [] | [] | [] | **MATCH** |
| inactive | [] | [] | [] | **MATCH** |

#### T3: the database's own audit entry is kept even when the session is a member of the agent role

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| privileged | 0 | 1 | 0 | **GAP** |

#### B1: backend: may run a case (STAFF)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### B2: backend: may list saved investigations (READERS)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | Y | Y | Y | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### B3: backend role check: inactive profile

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | None | None | None | **MATCH** |

#### B3: backend role check: no profile row

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | None | None | None | **MATCH** |

#### B3: backend role check: active officer

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | officer | officer | officer | **MATCH** |

#### B4: backend: a deactivated officer is still accepted inside the 60 s cache window (database refuses at once)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | first=officer, at 30 s=officer, at 61 s=None | None (no policy given) | stale for up to 60 s | **INFO** |


---

## Full results: AFTER the RBAC migration

Run: 2026-12-22 14:24. Cells: 220. UNEXPECTED 0, GAP 0, INFO 2, MATCH 218.

Persona names: unprofiled (signed in, no profile), inactive (officer, active=false), officer, senior (senior_officer), auditor, admin.
Y = the action succeeds, N = refused or nothing returned, a number = rows seen.

#### R1: read complaints

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 5 | 5 | 5 | **MATCH** |
| senior | 5 | 5 | 5 | **MATCH** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### R2: read investigations

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 5 | 5 | 5 | **MATCH** |
| senior | 5 | 5 | 5 | **MATCH** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### R3: read recommendations

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 4 | 4 | 4 | **MATCH** |
| senior | 4 | 4 | 4 | **MATCH** |
| auditor | 4 | 4 | 4 | **MATCH** |
| admin | 4 | 4 | 4 | **MATCH** |

#### R4: read evidence

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 1 | 1 | 1 | **MATCH** |
| senior | 1 | 1 | 1 | **MATCH** |
| auditor | 1 | 1 | 1 | **MATCH** |
| admin | 1 | 1 | 1 | **MATCH** |

#### D1: approve a normal case

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D2: reject and escalate (initiate an escalation)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D3: approve a case the recommendation says to escalate (final resolution)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D4: reject-and-escalate a case the recommendation says to escalate (accept the escalation)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D5: approve a case an officer already escalated (final resolution)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D6: override with a written justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### D7: override with NO justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | Y | **MATCH** |

#### D8: override with a blank justification (spaces)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | Y | **MATCH** |

#### S1: override with fewer than three ticks (safety constraint)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S2: override to an action that is not in the allowed list

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S3: override on a run that has no recommendation

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S4: approve with fewer than three ticks

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S5: approve on a run that has no recommendation

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### S6: record a decision in someone else's name

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### A1: read audit entries (officer: own or on cases they decided; global log only for auditor/admin)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 0 | 0 | 0 | **MATCH** |
| officer | 2 | 2 | 0 | **MATCH** |
| senior | 1 | 1 | 0 | **MATCH** |
| auditor | 5 | 5 | 5 | **MATCH** |
| admin | 5 | 5 | 5 | **MATCH** |

#### A2: a decision is audited by the database in the same transaction

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | Y | Y | N (done, but not audited by the database) | **MATCH** |
| senior | Y | Y | N (done, but not audited by the database) | **MATCH** |
| admin | Y | Y | N (done, but not audited by the database) | **MATCH** |

#### A3: write an audit row directly

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |

#### A4: edit or delete an audit row

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### A5: edit or delete a decision

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |

#### P1: read profiles (own row; admin all)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | 0 | 0 | 0 | **MATCH** |
| inactive | 1 | 1 | 1 | **MATCH** |
| officer | 1 | 1 | 1 | **MATCH** |
| senior | 1 | 1 | 1 | **MATCH** |
| auditor | 1 | 1 | 1 | **MATCH** |
| admin | 6 | 6 | 6 | **MATCH** |

#### P2: create a profile

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### P3: change own role to admin

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### P4: role change by an admin is written to the audit log

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | Y | Y | Y | **MATCH** |

#### P5: the only admin demotes themself (nothing stops it; no policy given)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| admin | Y | None | Y | **INFO** |

#### V1: deactivated at once: a decision is refused immediately

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | N | N | N | **MATCH** |

#### V2: deactivated at once: complaints are no longer readable

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | 0 | 0 | 0 | **MATCH** |

#### X1: read the mock banking schema through the API role

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### X2: create a pipeline run as a user (runs are made by the server's login only)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | N | N | N | **MATCH** |
| senior | N | N | N | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | N | N | N | **MATCH** |

#### T1: old server version also writes its decision audit entry: exactly one entry per decision

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | 1 | 1 | 1 | **MATCH** |

#### T2: other audit entries written by the backend login are not dropped

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| backend | 1 | 1 | 1 | **MATCH** |

#### D9: override with a too-short justification (9 characters)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D10: override with a justification of exactly 10 characters

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | Y | Y | Y | **MATCH** |

#### D11: a referral (reject-and-escalate) needs no ticks and no justification

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | Y | Y | Y | **MATCH** |

#### D12: override justified only by 12 x U+0009 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+000A (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+000B (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+000C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+000D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+001C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+001D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+001E (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+001F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+0020 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+0085 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+00A0 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+1680 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+180E (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2000 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2001 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2002 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2003 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2004 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2005 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2006 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2007 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2008 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2009 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+200A (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+200B (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+200C (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+200D (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2028 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2029 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+202F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+205F (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+2060 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+3000 (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### D12: override justified only by 12 x U+FEFF (blank or invisible)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | N | N | Y | **MATCH** |

#### A6: the override justification is preserved word for word and readable in the audit history (authorised readers only)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| senior | exact text | exact text | [] | **MATCH** |
| auditor | exact text | exact text | [] | **MATCH** |
| admin | exact text | exact text | [] | **MATCH** |
| officer | [] | [] | [] | **MATCH** |
| unprofiled | [] | [] | [] | **MATCH** |
| inactive | [] | [] | [] | **MATCH** |

#### T3: the database's own audit entry is kept even when the session is a member of the agent role

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| privileged | 1 | 1 | 0 | **MATCH** |

#### B1: backend: may run a case (STAFF)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | N | N | N | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### B2: backend: may list saved investigations (READERS)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| unprofiled | N | N | N | **MATCH** |
| inactive | N | N | N | **MATCH** |
| officer | Y | Y | Y | **MATCH** |
| senior | Y | Y | Y | **MATCH** |
| auditor | Y | Y | Y | **MATCH** |
| admin | Y | Y | Y | **MATCH** |

#### B3: backend role check: inactive profile

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | None | None | None | **MATCH** |

#### B3: backend role check: no profile row

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | None | None | None | **MATCH** |

#### B3: backend role check: active officer

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| - | officer | officer | officer | **MATCH** |

#### B4: backend: a deactivated officer is still accepted inside the 60 s cache window (database refuses at once)

| Role | Observed | Desired | Audit predicted for today | Result |
|---|---|---|---|---|
| officer | first=officer, at 30 s=officer, at 61 s=None | None (no policy given) | stale for up to 60 s | **INFO** |

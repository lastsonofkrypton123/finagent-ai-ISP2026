# Role-based access control audit (22 Dec 2026)

**Status: read-only audit and proposal. Superseded in part: the owner answered the policy questions on 22 Dec 2026 and the fixes are implemented on branch `feature/rbac-enforcement` (ADR 0011, migration 0007, `RBAC_TIER1_RESULTS_2026-12-22.md`, `RBAC_DEPLOYMENT_SEQUENCE.md`). Tier 2 is not started. At the time of the audit nothing was created, granted or changed.** No users, profiles, policies or data were modified; the held-out dataset was not opened. Prepared on `main` at `f840a39`.

## 1. What was reviewed
| Source | How |
|---|---|
| `supabase/migrations/*` (officer profiles, decisions, audit, RLS and grants) | read in full |
| Live project `ResolveUPI AI` (`bgmttidrjcdedffcidjs`) | **read-only SQL**: policy names, commands, roles, predicates of the key policies, RLS/force flags, grants for `anon` and `authenticated`, triggers, counts. Security advisors. |
| Backend: `web.py` (`_caller`, `_runs`, `_decide`), `decisions.py` (`RoleGate`, `OfficerDecisions`) | read |
| Frontend: `website/js/intake.js`, `app.js`, `auth.js` | searched for role and override handling |

**Result: the live database matches the migrations** (same policies, commands and, for the seven I compared, the same predicates; all tables have RLS, all but the two reference tables are also forced; `anon` has no grants; `authenticated` has only the grants in migration 6). The database holds **one auth user, an active admin**. The five other situations have never been exercised on the live project. Only the admin path has been used.

## 2. How the roles work today
- **Profiles.** There is no automatic profile on sign-up. A user without an `officer_profiles` row, or with `active = false`, gets `private.my_role() = NULL`, so every read policy returns no rows and every write is refused. They can read their own profile row (so the backend can see "inactive"). Roles: `officer`, `senior_officer`, `auditor`, `admin`.
- **Backend gate (`RoleGate`, 60-second cache).** `STAFF` = officer, senior officer, admin: may use `/api/cases`, `/api/case`, `/api/intake`, `/api/draft-reply`, `/api/ocr` and `/api/runs/<id>/decision`. `READERS` = STAFF + auditor: `/api/runs`, `/api/runs/<id>`, `/api/runs/<id>/audit`. `/api/db-status` is admin only.
- **Database (the real boundary for decisions and audit).** Decisions: insert only if `is_officer()` (officer, senior, admin), as oneself, on a visible run; `overridden` only for senior officer or admin; approvals need `[true,true,true]`; needs a recommendation; append-only. Audit log: read only by auditor and admin; append-only; the backend agent login appends. Profiles: readable by self or admin; insert/update admin only; every role/active change is logged by a trigger.

## 3. Intended permissions (the matrix to test)
Y = must succeed, N = must be refused (or return nothing). "UI" = through the website and its API; "DB" = directly against Supabase REST with that user's own token. Items marked ⚠ are policy questions for you (section 5).

| # | Function | Unprofiled | Inactive | Officer | Senior officer | Auditor | Admin |
|---|---|---|---|---|---|---|---|
| F1 | Sign in; read own profile row | Y (no row) | Y (`active=false`) | Y | Y | Y | Y |
| F2 | UI: list complaint inbox | N | N | Y | Y | N ⚠ | Y |
| F3 | UI: run a case / intake / draft reply / OCR | N | N | Y | Y | N | Y |
| F4 | UI: list saved runs, open one | N | N | Y | Y | Y | Y |
| F5 | DB: read complaints, runs, evidence, recommendations | N (0 rows) | N | Y | Y | Y ⚠ | Y |
| F6 | Record **approved** | N | N | Y | Y | N | Y ⚠ |
| F7 | Record **rejected_escalate** (no ticks needed) | N | N | Y | Y | N | Y |
| F8 | Record **overridden** with an action | N | N | N | Y | N | Y |
| F9 | Decide as another officer (`officer_id` ≠ self) | N | N | N | N | N | N |
| F10 | Approve with fewer than three ticks / without a recommendation | N | N | N | N | N | N |
| F11 | Read audit history (UI and DB) | N | N | N (empty) ⚠ | N (empty) ⚠ | Y | Y |
| F12 | Insert, update or delete audit rows (any path) | N | N | N | N | N | N |
| F13 | Update or delete a decision | N | N | N | N | N | N |
| F14 | Read other users' profiles | N | N | N | N | N | Y |
| F15 | Create or change a profile (role, active) | N | N | N | N | N | Y |
| F16 | Self-promote: change own role | N | N | N | N | N | Y (logged) ⚠ |
| F17 | `/api/db-status` | N | N | N | N | N | Y |
| F18 | Read `mock_bank` schema or tables through the API | N | N | N | N | N | N |
| F19 | Revocation: after `active=false`, decisions and reads fail at once; backend pipeline calls fail within the 60 s cache | n/a | n/a | Y | Y | Y | Y |

## 4. Gaps and findings (ranked)
1. **Senior officer override has no control (missing functionality).** The database and `decisions.py` already allow `overridden` plus `override_action` for senior officers and admins. The website cannot send it: the officer panel has only Approve and Reject, and the page does not know the user's role (there is no `/api/me`). Result: the override path is untested end to end and unusable.
2. **Escalation has no routing.** A recommendation marked "escalate" can be approved by any officer. "Reject and escalate to a senior officer" records a decision, but nothing shows senior officers a queue, assigns it, or requires their sign-off. The words in the UI promise more than the system does.
3. **Only the admin role has ever been tested live**, one account. Officer, senior officer, auditor, inactive and unprofiled behaviour is from reading policies, not from running them (already item 1 in `REMAINING_TASKS.md`).
4. **No admin tooling.** Profiles are created by hand in SQL or the dashboard, after the person has signed up. There is no UI or API to list staff, set a role or deactivate someone.
5. **Last-admin lockout.** The only admin can set their own role or `active` to something else (allowed by policy, logged). Nothing prevents zero active admins; recovery would need the dashboard.
6. **Separation of duties.** An admin can decide, override, read the audit log and edit roles. Auditors cannot decide (good), but officers and senior officers cannot read the audit log at all, so the page's "Show audit history" button shows an empty list with a note for them. The button should be role-aware.
7. **Revocation delay.** The backend caches the role for 60 s, so a just-deactivated user could still start a pipeline run (model cost) for up to a minute. The database itself refuses their decisions immediately.
8. **Multiple decisions on one run are allowed** (append-only, newest wins in the list). Nothing says who may supersede whom. Currently 0 runs have more than one decision.
9. **Audit is written in two steps.** The decision row is inserted as the officer, then the backend appends the audit entry; if the second step fails, the response says `audited:false` but the decision stands. Refused attempts (403) are not logged anywhere.
10. **Sign-up is open** (email and Google): anyone can create an auth user. They get nothing without a profile, but the user list can fill with unprofiled accounts. Supabase's advisor also reports **leaked-password protection disabled** (dashboard setting; may depend on the plan).
11. **Auditor reach is wider in the database than in the backend.** The database lets an auditor read complaints and evidence (F5), the backend refuses `/api/cases` (F2). Probably what you want (auditors review, do not work cases); it needs your confirmation so the tests assert the intended behaviour.
12. Minor: `ref_root_causes` and `ref_actions` do not force RLS (only matters for the table owner); role-change audit rows use `actor_kind = 'officer'` even for admins.

## 5. Questions for you (answers change the tests, not the safety of this plan)
- ⚠ Should an auditor read complaints and evidence directly (F5), and should the inbox stay closed to them (F2)?
- ⚠ Should the admin be allowed to approve and override, or only manage people and read audit (separation of duties)?
- ⚠ Should officers (not only auditors and admins) see the audit history of their own decisions?
- ⚠ Should approving a recommendation that says "escalate" need a senior officer?
- ⚠ Should an override need a written reason? (Proposed: yes, notes required, enforced by a database check.)

## 6. Safe method for dedicated test accounts and live tests (proposal, not started)
**Principle: prove the policies somewhere harmless first, then run the smallest possible live check.**

**Tier 1: local, throwaway database, no live risk.** Extend the existing migration validator (ADR 0010: throwaway `pgserver` PostgreSQL in a virtual environment outside the repository, with the Supabase shim) with an RLS test per cell of the matrix. It seeds six personas, switches to `authenticated` with that persona's id in the JWT claims, and asserts every Y and N above, including F9, F10, F12, F13, F16 and F19. It also adds backend tests (fake transport) for `RoleGate` and `_caller` per role. Needs your OK to install `pgserver` (it is not installed now). The shim imitates Supabase, so this proves the SQL, not Supabase itself, which is why Tier 2 exists.

**Tier 2: live smoke test with five dedicated accounts.**
- Accounts (you create them; I never see passwords): `rbac-officer`, `rbac-senior`, `rbac-auditor`, `rbac-inactive`, `rbac-unprofiled`, as plus-addressed or dedicated mailboxes you control, created with the dashboard's "Add user" (auto-confirmed) or the normal sign-up page. **No second admin** is created: admin cells use your real admin account, and the admin write policies are covered in Tier 1.
- Profiles (after you approve, I would insert them with SQL): full name prefixed `TEST-RBAC`, role as named, `rbac-inactive` with `active=false`, `rbac-unprofiled` with no row. Each insert is logged by the existing trigger. Nobody gets admin.
- Execution: I cannot type passwords, so you sign each account in once in the built-in browser pane; I then run the matrix with that session's own requests (the token stays inside the page; I do not read or store it). Negative cells leave no data. Positive cells that write (F6, F7, F8) are limited to **one dedicated mock run** (a mock-mode run, flagged `is_mock`) and about six decision rows tagged `RBAC-TEST` in `notes`.
- Data caveat, stated now: decisions and audit rows are append-only by design and cannot be deleted. Those rows stay permanently. Only dev complaints (`C-DEV-*`) are used; the held-out set is never touched.
- Cleanup: set the four test profiles `active=false` (rows with decisions cannot be deleted because of the foreign key); you may delete the unused auth users in the dashboard. Everything else untouched.
- Stop rules: any unexpected "Y" on a negative cell stops the run and is reported before anything else; no grant, policy or role is changed by me during testing.

## 7. Proposed work after the audit (each needs its own approval)
1. Tier 1 test harness (tests only).
2. `/api/me` (role, active) and a role-aware officer panel: hide audit button unless auditor or admin; **senior officer override control** (action chosen from the allowed action list, written reason required, shown only to senior officers and admins, recorded and audited).
3. A migration (reviewed before applying): require a reason on overrides; optional guard for the last active admin; optional senior sign-off on escalate recommendations, depending on your answers in section 5.
4. Optional: staff-management view for admins; senior queue for escalated cases; log refused attempts.

## 8. Approvals I am waiting for
Nothing below has been done: (a) install `pgserver` for Tier 1; (b) you create the five accounts; (c) I insert four test profiles and create one mock run; (d) the Tier 2 run; (e) any of the code or migration changes in section 7.

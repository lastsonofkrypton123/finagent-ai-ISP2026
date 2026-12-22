# Role policy for escalation, overrides and the audit log, enforced by the database

**Status: adopted by Rudra Mehta on 22 December 2026 (working alone). Implemented in migration 0007 and the officer panel on branch `feature/rbac-enforcement`; migration 0007 applied to the live database on 22 December 2026; the page and server changes merged the same day (PR 79). Not confirmed by anyone else.**

## Context
The 22 Dec 2026 access audit (`docs/planning/RBAC_AUDIT_2026-12-22.md`) and a matrix test on a throwaway PostgreSQL (`docs/planning/RBAC_TIER1_RESULTS_2026-12-22.md`) showed that the live policies matched the migrations but not the intended role policy: any officer could approve an escalated case, overrides needed no reason, officers could not see their own audit entries, the database wrote no audit entry for decisions (the web server did, afterwards), and the website had no override control.

## Decision (owner's answers of 22 Dec 2026)
1. **Auditors** read stored complaints, investigations and evidence. They cannot run cases or decide. (Unchanged.)
2. **Admins** may approve and override in the academic prototype, with full audit recording.
3. **Officers and senior officers** see audit entries they made, or entries on runs where they recorded a decision; not the global log. Auditors and admins see the whole log.
4. **Escalation.** Any officer may *refer* a case to a senior officer (the database kind `rejected_escalate`). A case is *escalated* when the agent's recommendation says escalate or an officer already referred it. Approving or overriding an escalated case needs a senior officer or an admin (an admin counts as senior, per decision 2). Where the agent already recommends escalation, the officer's button reads **"Refer to senior officer"**; it must not imply that the recommendation was rejected.
5. **Overrides** need a written justification of at least 10 characters once every leading and trailing blank is removed (tabs, line breaks, Unicode spaces and invisible characters, not only ordinary spaces). The justification is stored with the decision and copied, as written, into its audit entry. They still pass every safety constraint: all three review ticks, an existing recommendation, an action from the allowed list, the officer's own name, and only a senior officer or admin may override.

## How it is enforced
* **The database is the boundary** (migration `20261222095204_rbac_enforcement.sql`): a check constraint (reason), a changed insert policy for decisions (escalation), a changed read policy for the audit log, and an insert trigger that writes the audit entry in the same transaction as the decision.
* **The server** (`decisions.py`) rejects an override without a reason before calling the database and explains refusals; `GET /api/me` tells the page the signed-in role and the actions a senior officer may choose.
* **The page** (`website/js/officer-policy.js`) offers only the buttons the role may use. It is a convenience: a bypassed page still hits the database rules.

## Alternatives considered
* **Enforce only in the server.** Rejected: the officer's own token can call the database directly; the database must refuse.
* **A separate "escalations" table and queue.** Not needed to enforce the policy; deferred. Referred cases are recorded but there is still no senior queue (see `docs/planning/REMAINING_TASKS.md`).
* **Keep the server's audit write and add the trigger.** That gives two entries per decision. The migration adds a guard that ignores the backend login's copy, so old and new server versions can both run during the change, and the server's call is removed in a later clean-up.

## Consequences and limits
* The evidence is a PostgreSQL 16 scratch database with a stand-in for Supabase's auth, 220 cells; the live behaviour of the new policies is **not yet tested** (Tier 2 needs the owner's approval).
* An admin can still decide and read the whole log (decision 2), so there is no separation of duties for admins. The only admin can still demote themself; not changed.
* The role check in the server is cached for up to 60 seconds; the database refuses at once.
* A referred case has no assigned owner or queue yet; a senior officer sees it only through the saved investigations list.

# Remaining tasks (22 Dec 2026)

Status after PR 76 and the production deployment. Items are unchecked unless they were **verified**; "owner-reported" means the project
owner said it was done and it has not been re-checked. Order inside each section is by importance. The honesty rules in `CLAUDE.md` apply
to every item: nothing here is to be reported as confirmed until it is.

## 1. Role testing (production and local)
- [x] Admin sign-in (email) runs a case, saves it, records an approval and a rejection (owner-reported; the database holds 3 `approved` and 2 `rejected_escalate` decisions, made by the owner's account(s))
- [x] Google sign-in works locally (owner-reported); production Google login owner-reported as part of the production test
- [ ] Create test accounts and profiles (needs the owner's go-ahead: a live-database change): `officer`, `senior_officer`, `auditor`, and an unprofiled sign-up
- [ ] Unprofiled sign-up gets 403 on every data route on production (unit-tested with fakes only)
- [ ] Inactive officer gets 403
- [ ] Officer cannot record an `overridden` decision (database policy); senior officer and admin can; the panel has **no override control yet**, so add one or decide it is out of scope
- [ ] Auditor reads runs and the audit history, cannot decide or run cases
- [ ] Admin `/api/db-status` returns `ok: true` on production
- [ ] Audit log shows `investigation_saved`, `investigation_requested`, `officer_decision_*` rows for one run (owner to confirm as auditor/admin)

## 2. Agent reliability
- [ ] Known failure DEV-037 (`docs/engineering/DEV-037-known-limitation.md`): decide among extracting the working-day count in code, teaching Intake to extract it, or leaving it. Decide **before** the held-out run
- [ ] Measure the ported Decision checks and mandatory `reasoning` with a live model on the 40 dev cases (no live run since the integration; the 39/40 figure predates it)
- [ ] Measure the reply retry after a Sarvam token limit with the live model; record time per reply
- [ ] Vercel 60 s function limit: time live cases on production (Hindi and Gujarati especially); raise the limit if the plan allows, or shorten the chain
- [ ] Serverless rate limit is per instance: decide whether a shared limit (database or an edge limit) is needed before wider use
- [ ] Model label is stored as "live model" instead of `sarvam-105b` in `pipeline_runs.model_label`: small fix
- [ ] Reject button clears the three ticks (accepted by the database, odd for the user): decide
- [ ] Native-speaker review of Hindi, Gujarati and the assumed languages
- [ ] Cost per case (tokens are counted; prices are not checked)
- [ ] Real single-agent baseline run (needs an Anthropic key) and comparison

## 3. MCP integration (branch `mcp-readonly-tools`, not merged)
- [ ] Decide whether MCP is in scope for the final deliverable (the TA's expectation is not written down)
- [ ] If yes: port only the MCP server, client and tool cards onto `main`'s `lookup.py`, `rules.py`, `vocab.py` and Decision Agent; do not merge the branch's `decision.py`, `investigation.py` or `lookup.py`
- [ ] Record the `fastmcp` dependency against ADR 0002 (standard library first) and ask before installing
- [ ] Renumber its ADRs (its 0008 and 0009 collide with merged ADRs); renumber `claude/modest-shannon-6414ei`'s proposed ADR 0010 (Communication Agent) to 0011
- [ ] Keep read-only: MCP tools must not expose reversal, payment or message-sending, and must not expose held-out data

## 4. Regulatory and source verification
- [ ] Manual verification of sources is **incomplete**: re-read `C:\dev\source-verification\Manual_Verification_Checklist.xlsx` before reporting any count
- [ ] Read the scanned NPCI circulars (IDs 51, 52, 26, 17, 54, 9, 18, 28, 16) and the RBI AI guidance (ID 11)
- [ ] Confirm the currency of RBI/2019-20/67 and of the 1 Jan 2027 liability/compensation amendments; until then no rule is labelled current (the engine says "currency unverified")
- [ ] Liability-cap account-type mapping and day-type (working day) definitions are gaps the rule engine sends to human review: have a domain reader check them
- [ ] TA approval of the automated verification approach: **not confirmed**; ask, do not claim
- [ ] Pricing, buyer, budget and competitor gap remain unvalidated hypotheses (talk to target institutions)

## 5. Held-out evaluation (once, at the very end)
- [ ] Freeze the design first: DEV-037 decision, prompts, rules, models, thresholds
- [ ] Disclose the leakage event (all 60 labels, including the held-out `escalate` field, were printed once on 20 Dec; nothing was tuned; recorded in `LOG.md`) with any held-out result
- [ ] Run `python -m evaluation.run_eval --set eval --final` **once**, only with the owner's explicit go-ahead, using the same model and settings as the frozen dev run; record the file; do not rerun after seeing it
- [ ] Refresh `tools/build_results_data.py` and the Trust page numbers from that run; keep the dev score labelled optimistic
- [ ] The Trust page currently says "257 automated tests" and "last updated 20 Dec 2026" (there are 293): update with the next website change (not in this documentation PR, because it changes the deployed app)

## 6. Final deliverables
- [ ] ISP Expo prototype demo: rehearse the production URL and the local `--db` and JSON-only backups; decide who presents which part
- [ ] Booth number, contact email, slides link and public site URL in `website/config.js` (empty today)
- [ ] Presentation deck: still shows four agents (Evidence Agent) and older wireframes; update to the three-agent design and the as-built screens
- [ ] Wireframes 03 to 05 (HTML and PNG) still say "proposed ADR 0009"
- [ ] 400-word independent reflection, written by the team without AI (PDF); submit on Google Classroom before 9:30 AM on the next class day
- [ ] Create and push tag `session-02` (and later sessions) only when the owner asks; never move `session-01`
- [ ] Teammates (Aryan, Ahmad): confirm or reject ADR 0009; review the answer key and scenario mix; role split and Ahmad's surname
- [ ] Update `PROJECT_CONTEXT.md` and the README disclosure with real manual-verification counts

## 7. Repository hygiene (needs the owner's decision; nothing here was done)
- [ ] Copy the original folder's git-ignored `results/` and `.env` somewhere safe before removing any worktree
- [ ] Remove the `-int` and `-inbox` worktrees once no longer needed (everything is on `main`)
- [ ] Remove `supabase_client.py` and its test (unused by the app) or give it a use
- [ ] Decide what to do with superseded remote branches (`claude/inspiring-ptolemy-…`, `claude/sweet-thompson-…`, `db/initial-schema`): keep for history or delete (no deletion without the owner)
- [ ] Rotate again if any credential is ever shared; keep `.env` copies in step (the Sarvam key and database password were rotated on 21 Dec after a screenshot exposure; the Anthropic key line was not checked)

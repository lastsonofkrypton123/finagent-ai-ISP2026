# ResolveUPI AI

**An Agentic AI Solution for UPI Dispute Resolution**

**Course:** Reimagining Finance with Agentic AI

**Institution:** Ahmedabad University

## Team Members

Final three-member team:

- **Rudra Mehta** ([lastsonofkrypton123](https://github.com/lastsonofkrypton123))
- **Aryan Patel** ([aryanp8-gif](https://github.com/aryanp8-gif))
- **Ahmad** ([ahmadm1506](https://github.com/ahmadm1506))

## Problem Statement

When UPI transactions fail, remain pending or result in incorrect debits, bank operations teams may need to investigate records across multiple banking systems. Manual investigation can be time-consuming, inconsistent and prone to errors.

## Our Proposed Solution

ResolveUPI AI is an AI-powered investigation agent designed to assist Indian banks in resolving UPI payment disputes.

The agent will:

- Analyse core banking records, UPI switch logs and simulated NPCI transaction status.
- Identify the root cause of payment disputes.
- Provide evidence-backed explanations.
- Check applicable, verified RBI and NPCI rules.
- Recommend corrective actions.
- Draft customer-friendly responses.
- Escalate uncertain cases for human review.

A human bank officer will retain final decision-making authority. The agent will not independently reverse transactions or transfer money.

## What Makes Our Product Different?

Our proposed solution combines multi-source investigation, root-cause analysis, regulatory rule checking and customer response drafting within a single workflow.

Our initial competitor research suggests a potential gap in this combined workflow. **This gap is unverified:** the Session 02 source verification found no evidence of a competing agentic UPI dispute product, but absence cannot be proved from web pages, so it remains subject to further verification.

## Data and Implementation

The prototype will use synthetic transaction records, simulated banking logs and fictional customer complaints. No real customer or confidential banking data will be used.

## Proposed Team Responsibilities

*Provisional until all three members confirm. Everyone learns the whole project; testing, debugging, documentation, source verification and presentation are shared.*

- **Rudra Mehta:** Overall system architecture, agent development and orchestration, deterministic rule engine, final integration and GitHub repository management.
- **Aryan Patel:** Synthetic dataset creation, ground-truth labels, three mock banking systems, and transaction lookup and data retrieval tools.
- **Ahmad:** Human approval interface, Communication Agent and customer response drafting, evaluation framework and results dashboard.

## Current Status

**Session 02 (11 December 2026):** ResolveUPI AI, the UPI Dispute Resolution Agent, is our **final selected project** for the three-member team.

- Problem brief: [docs/products/PROBLEM_BRIEF.md](docs/products/PROBLEM_BRIEF.md) (the four faculty questions, customers, solution, feasibility, human oversight)
- Research: [docs/products/research/FINAL_VERIFIED_RESEARCH.md](docs/products/research/FINAL_VERIFIED_RESEARCH.md) and [docs/products/research/RESOLVEUPI_EVIDENCE_SUMMARY.md](docs/products/research/RESOLVEUPI_EVIDENCE_SUMMARY.md)
- Progress log: [LOG.md](LOG.md)
- Design decisions: [docs/decisions/](docs/decisions/) (ADRs 0001 to 0010) and the development plan: [docs/planning/IMPLEMENTATION_PLAN.md](docs/planning/IMPLEMENTATION_PLAN.md)
- Intended architecture (ADR 0009, adopted by Rudra on 19 December 2026, **pending confirmation by Aryan and Ahmad**): three AI agents (Intake, Decision, Communication) plus a deterministic Python Evidence module, with a single-agent baseline for comparison. Open blockers are listed in docs/planning/IMPLEMENTATION_PLAN.md section 8.
- Architecture as built: [docs/architecture/CURRENT_ARCHITECTURE.md](docs/architecture/CURRENT_ARCHITECTURE.md). Remaining tasks: [docs/planning/REMAINING_TASKS.md](docs/planning/REMAINING_TASKS.md). Repository audit: [docs/planning/REPOSITORY_AUDIT_2026-12-22.md](docs/planning/REPOSITORY_AUDIT_2026-12-22.md).
- Development status (22 December 2026): the three-agent prototype with a database is **deployed to production**; evaluation, role testing, verification and deliverables are not complete. Details:

| Status | What |
|---|---|
| **Implemented and deployed** (on `main`, PR 76, 22 Dec 2026; 293 tests pass) | **Pipeline:** Intake Agent (model) → `evidence.py` (deterministic lookups in three JSON mock systems) → rule check (`rules.py`, code) → one Decision Agent (`agents/decision.py`; code rejects answers that disagree with the records, lowers a required escalation, cite unreal evidence or compensation, or lack `reasoning`; one retry, then a person) → Communication Agent (draft reply, never sent), chained by `orchestrator.py`; OCR; officer decision panel; complaint inbox; Supabase email and Google sign-in; active-officer role gate. **Data:** 60 labelled synthetic cases (40 dev, 20 held out). **Evaluation:** single-agent baseline, metrics, `run_eval` with architectures `baseline`, `decision_pipeline`, `multi_agent`. **Website:** `website/` (3D home, sandbox, trust page, Try page). Details: `docs/architecture/CURRENT_ARCHITECTURE.md` |
| **Database (on `main`, in use)** | Supabase PostgreSQL, six migrations applied (`supabase/migrations/`), row-level security, restricted backend login (credentials only in `.env` and Vercel variables), the 40 dev complaints loaded; held-out data and labels are not in it. With `--db` (and on Vercel) every investigation is saved in one transaction (complaint, Intake claim, evidence, rule results, recommendation, reply draft, audit rows); officer decisions are written as the signed-in officer; audit history is read by auditors and admins. The agents still read the JSON mock systems, not the database copy. Design: `docs/design/database/` |
| **Deployed** | Production on Vercel (`main` deploys to production; branches to previews): static site plus one Python function (`api/index.py`) with the four environment variables set in Vercel. Production `/api/health` and 401/404 checks were verified on 22 Dec 2026; the owner reported a manual production workflow test (not re-verified here) |
| **Unmerged** (remote branches only; see `docs/planning/REPOSITORY_AUDIT_2026-12-22.md`) | `mcp-readonly-tools`: MCP server and FastMCP client plus an older Decision Agent and lookup layer (needs porting onto `main`, not merging; ADR numbers collide; `fastmcp` conflicts with ADR 0002 until decided). `claude/modest-shannon-6414ei`: proposed Communication Agent ADR (number collides with ADR 0010). Superseded: `claude/inspiring-ptolemy-rsa76n`, `claude/sweet-thompson-avbxuz`, `db/initial-schema`. Not for `main`: `claude/compassionate-cray-2rzqgl`, `claude/intake-prototype-throwaway` |
| **Not done or not verified** | Full list with checkboxes: `docs/planning/REMAINING_TASKS.md`. Main items: officer, senior officer, auditor and unprofiled roles untested on the real project; DEV-037 (`docs/engineering/DEV-037-known-limitation.md`); the ported Decision checks, mandatory reasoning and the reply retry not measured with a live model; Vercel 60 s limit untimed; held-out run (once, after the design is frozen; leakage event disclosed in `LOG.md`); manual regulation and source verification incomplete (no rule confirmed current); MCP not integrated; baseline never run with a real Anthropic key; cost per case; native-speaker review; wireframes 03 to 05 and the deck show the older design; ADR 0009 adopted by Rudra alone; the Trust page still says 257 tests and 20 Dec |


**Verification status:** sources were checked by an automated process. Manual verification has started but is **not complete**; no individual source is recorded as manually confirmed yet.

**Regulations:** rules cited in the research carry their dates, and none is presented as a current requirement unless confirmed. RBI's liability and compensation amendments take effect on 1 January 2027; NPCI circular details are secondary summaries until the scanned circulars are read.

**Pricing:** the proposed plans (revised 24 Dec 2026, on the website's Pricing page) are Pilot Rs 10,000/month (1,000 investigations), Professional Rs 30,000/month (5,000), Enterprise Rs 75,000+/month (custom volume); Rs 5 per additional investigation on Pilot and Professional. They are **unvalidated business hypotheses** and not a sales offer.

**Still open:** manual verification and interviews with target institutions.

---

# finagent-ai-ISP2026

Team project for the ISP course **Reimagining Finance with Agentic AI** (December 2026).

## About

This repository holds our team's work on applying agentic AI to finance.

## Team

- [lastsonofkrypton123](https://github.com/lastsonofkrypton123) (Rudra Mehta)
- [aryanp8-gif](https://github.com/aryanp8-gif) (Aryan Patel)
- [ahmadm1506](https://github.com/ahmadm1506) (Ahmad)

## Getting started

### Database (Supabase PostgreSQL)

The officer-workspace database is **built, loaded and used by database mode** (`--db`, and the Vercel deployment): the agents' outputs, officer decisions and audit entries are stored there, but the agents still read the JSON mock systems. Six validated migrations in `supabase/migrations/` (design: `docs/design/database/`) are applied to the project, with row-level security, a `private` schema for helper functions, a mock-bank schema that the API does not expose, and a restricted backend login whose credentials live only in `.env` (`RESOLVEUPI_BACKEND_DSN`, see `.env.example`). The 40 synthetic development complaints and their 38 / 38 / 37 mock records are loaded (`tools/load_dev_data.py`); the held-out set and ground truth are not in the database. Check the setup with `python tools/validate_migrations.py` (throwaway PostgreSQL) and `python tools/verify_backend_role.py` (real project, rolled back); both need `psycopg` (ADR 0010).
### Run the website and the agents on your laptop

**Database mode (optional, `--db`):** `python tools/run_web.py --db` also saves every investigation in the Supabase database through the restricted backend login: the complaint, the three agents' outputs, the evidence lookups, the rule results, the recommendation and the reply draft (always `sent = false`), all in one transaction, plus audit entries. `GET /api/runs` lists saved investigations, `GET /api/runs/<id>` shows one, `POST /api/runs/<id>/decision` records the signed-in officer's decision (written with the officer's own token, so the database's row-level security decides who may approve or override) and `GET /api/runs/<id>/audit` shows the audit history to auditors and admins. It needs `pip install "psycopg[binary]"` (use a `.venv`) and `RESOLVEUPI_BACKEND_DSN` in `.env`. Without `--db` the JSON-only demo runs exactly as before and is the backup. Tested here: one real investigation saved and read back from the live project with scripted models; the officer-decision write needs a signed-in officer and has only been tested with fakes.

**Public deployment (live):** `api/index.py` with `vercel.json` runs the same API on Vercel from environment variables only; the database and the active-officer role check are always on there, and the sign-in check cannot be turned off. Required Vercel environment variables: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `SARVAM_API_KEY`, `RESOLVEUPI_BACKEND_DSN` (set them in the Vercel dashboard, never in the repository). Merging to `main` deploys to production, so test a branch preview first. `GET /api/db-status` (admin only) tests the database connection with secrets removed.

**Where cases come from:** the Try page has a complaint inbox (`GET /api/cases`) that lists the synthetic complaints in `data/cases/`; you can also paste a complaint or upload an image (OCR). The held-out 20 stay out of the inbox unless the server is started with `--include-heldout`.

```powershell
copy .env.example .env      # then fill in your own values; .env is git-ignored, never commit it
python tools/run_web.py     # open http://localhost:8000
```

Without keys, `python tools/run_web.py --mock --no-auth` runs everything with scripted stand-in models (plumbing only, not a result).
For real models set in `.env`: `MOCK_LLM=0`, `LLM_PROVIDER=sarvam` and `SARVAM_API_KEY` (or `LLM_PROVIDER=openai` with the three
`OPENAI_COMPAT_*` values), plus the two `NEXT_PUBLIC_SUPABASE_*` values for sign-in. Restart the server after editing `.env`.
Evaluate on the development cases with `python -m evaluation.run_eval --set dev --architecture multi_agent`
(set `MOCK_LLM=1` for a no-cost plumbing check). The held-out set may be run once, at the very end, with `--set eval --final`.
After a real run, `python tools/build_results_data.py` refreshes the Trust page numbers. Use only invented complaints: models and OCR are third-party services.

```bash
git clone https://github.com/lastsonofkrypton123/finagent-ai-ISP2026.git
cd finagent-ai-ISP2026
```

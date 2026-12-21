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
- Design decisions: [docs/decisions/](docs/decisions/) (ADRs 0001 to 0009) and the development plan: [docs/planning/IMPLEMENTATION_PLAN.md](docs/planning/IMPLEMENTATION_PLAN.md)
- Intended architecture (ADR 0009, adopted by Rudra on 19 December 2026, **pending confirmation by Aryan and Ahmad**): three AI agents (Intake, Decision, Communication) plus a deterministic Python Evidence module, with a single-agent baseline for comparison. Open blockers are listed in docs/planning/IMPLEMENTATION_PLAN.md section 8.
- Development status (20 December 2026): prototype in progress, not complete. Details:

| Status | What |
|---|---|
| **Implemented** (on `main`, 158 tests pass) | Three JSON mock banking systems and read-only lookups; `rules.json` and rule engine; 60 labelled synthetic cases (40 dev, 20 held out); config and LLM wrapper with mock mode and optional Sarvam; single-agent baseline; metrics and `run_eval`; Intake Agent; Communication Agent; Supabase read helper; wireframes 01 to 06; expo website in `website/` (3D home, how it works, mock-mode sandbox, trust page, team page, Supabase login UI; the 18 Dec page is kept as `website/entrance.html`) |
| **Database (on `main`, PRs 73 and 74; no application code uses it yet)** | Supabase PostgreSQL: six migrations in `supabase/migrations/` applied to the project, row-level security, `private` schema, a mock-bank schema that the API does not expose, a restricted backend login (credentials only in `.env`), the 40 synthetic dev complaints and their mock records loaded; held-out data and labels are not in it. Design and validation in `docs/design/database/`. |
| **Built on `integrate/decision-validation`, in a pull request and not yet merged to `main`** (21 Dec 2026, 282 tests pass) | **Pipeline:** Intake Agent, `evidence.py` (deterministic code), rule check (code), one unified Decision Agent (`agents/decision.py`: it receives the Intake Claim, the Evidence and the rule results from the orchestrator; it sees only the reference, amount and category, never the complaint text; code rejects an answer whose root cause disagrees with the records, whose reversal or delay does not match, whose evidence or compensation is not grounded in the Evidence and the calculated rule result, whose `reasoning` is missing or blank, or that lowers an escalation code already requires; one retry, then human review; PR 72's checks were ported into it and its 19 tests kept), Communication Agent (draft reply in the complaint's language, never sent), chained by `orchestrator.py`; registered in the evaluation as `multi_agent`. **Server and site:** `python tools/run_web.py` serves the site plus `/api/intake`, `/api/draft-reply`, `/api/case` and `/api/ocr`, all behind a Supabase sign-in check, rate limit and size limits; the Try page has a live case box (with image upload) that shows every step, a "Run this case live" button on each sandbox case, and an officer decision panel that records a choice in the page only (nothing stored or sent); the Trust page shows measured results from real runs. **OCR:** Sarvam Vision reads PNG or JPEG images into the complaint box (checked by the user on a real call). **Models:** `LLM_PROVIDER` is `claude`, `sarvam` or `openai` (any OpenAI-compatible service, tested with fakes only); the first real run used `sarvam-105b` for all three agents. **Results:** with Sarvam on the 40 dev cases, run 1 scored 24/40 strict (60%) and, after fixes made by reading its failures, run 2 scored 39/40 (97.5%), which is optimistic; the held-out set has not been run, there is no real baseline run and no cost figure. Known limitation: DEV-037 (Intake does not extract the working-day count). |
| **Unmerged** (remote branches only) | `claude/sweet-thompson-avbxuz`: only its older duplicate `site/` is left unmerged (its live Intake code was ported, see Partially implemented). `mcp-readonly-tools`: MCP server and FastMCP client, a Decision Agent with a mock model, `investigation.py` (needs reconciling with canonical lookups, rules and `vocab.py`; its ADR numbers 0008 and 0009 collide). `claude/compassionate-cray-2rzqgl`: off-topic `forecast.py`. `claude/intake-prototype-throwaway`: prototype, not for main |
| **Not done or not verified** | The known failure DEV-037 (an unauthorised-claim case answered with the wrong action label; see `docs/engineering/DEV-037-known-limitation.md`); Held-out run (once, only after the design is frozen); real single-agent baseline run (needs an Anthropic key) and a comparison with it; cost per case; Supabase against a real project beyond the user's own sign-in; native-speaker review of Hindi, Gujarati and the 8 assumed languages; rule currency (no rule is confirmed current); MCP tools branch (`mcp-readonly-tools`) reconciliation; an ADR for the Decision model choice and OCR; wireframes 03 to 05 and the presentation deck still show the older design; ADR 0009 was adopted by Rudra alone and no teammate has confirmed it |


**Verification status:** sources were checked by an automated process. Manual verification has started but is **not complete**; no individual source is recorded as manually confirmed yet.

**Regulations:** rules cited in the research carry their dates, and none is presented as a current requirement unless confirmed. RBI's liability and compensation amendments take effect on 1 January 2027; NPCI circular details are secondary summaries until the scanned circulars are read.

**Pricing:** the pilot (Rs 3 to 6 lakh) and annual licence (Rs 18 to 45 lakh) ranges in the problem brief are **unvalidated business hypotheses**.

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

The officer-workspace database is **built and loaded, but no application code reads it yet**. Six validated migrations in `supabase/migrations/` (design: `docs/design/database/`) are applied to the project, with row-level security, a `private` schema for helper functions, a mock-bank schema that the API does not expose, and a restricted backend login whose credentials live only in `.env` (`RESOLVEUPI_BACKEND_DSN`, see `.env.example`). The 40 synthetic development complaints and their 38 / 38 / 37 mock records are loaded (`tools/load_dev_data.py`); the held-out set and ground truth are not in the database. Check the setup with `python tools/validate_migrations.py` (throwaway PostgreSQL) and `python tools/verify_backend_role.py` (real project, rolled back); both need `psycopg` (ADR 0010).
### Run the website and the agents on your laptop (inbox work on `integrate/complaint-inbox`, on top of `integrate/decision-validation`)

**Database mode (optional, `--db`):** `python tools/run_web.py --db` also saves every investigation in the Supabase database through the restricted backend login: the complaint, the three agents' outputs, the evidence lookups, the rule results, the recommendation and the reply draft (always `sent = false`), all in one transaction, plus audit entries. `GET /api/runs` lists saved investigations, `GET /api/runs/<id>` shows one, `POST /api/runs/<id>/decision` records the signed-in officer's decision (written with the officer's own token, so the database's row-level security decides who may approve or override) and `GET /api/runs/<id>/audit` shows the audit history to auditors and admins. It needs `pip install "psycopg[binary]"` (use a `.venv`) and `RESOLVEUPI_BACKEND_DSN` in `.env`. Without `--db` the JSON-only demo runs exactly as before and is the backup. Tested here: one real investigation saved and read back from the live project with scripted models; the officer-decision write needs a signed-in officer and has only been tested with fakes.

**Public deployment (prepared, not deployed):** `api/index.py` with `vercel.json` runs the same API on Vercel from environment variables only; database mode there also requires an active officer profile for every data route. Required Vercel environment variables: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `SARVAM_API_KEY`, `RESOLVEUPI_BACKEND_DSN` (set them in the Vercel dashboard, never in the repository). Test a preview before production.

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

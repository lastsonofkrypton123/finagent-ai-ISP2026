# Current architecture (as merged on `main`, 22 Dec 2026)

This describes what is **implemented on `main` after PR 76** (merge `a977d66`) and deployed to production. It is the as-built
companion to the decisions in `docs/decisions/` (ADR 0009 is the intended design; the unmerged ADR 0001 text still says four
agents). Where something is built but not verified, it says so.

## 1. One investigation, end to end

```
complaint text (typed, inbox, or OCR of an image)
  -> Intake Agent        (model)   reads the complaint into a quoted Claim; no tools; nulls for gaps; quote-checked; one retry
  -> Evidence            (code)    evidence.py: read-only lookups in core banking, UPI switch, NPCI status; conflicts and gaps kept, never resolved
  -> rule planning       (code)    orchestrator.plan_rules + rules.py: which rule applies, deadline, delay, compensation (from rules/rules.json)
  -> Decision Agent      (model)   proposes root cause, action, escalate, compensation, evidence ids, reasoning
       validate()        (code)    rejects an answer that disagrees with the records; one retry, then human review
  -> Communication Agent (model)   drafts a reply in the complaint's language; never sent; number check; one retry after a token limit
  -> officer panel       (human)   three checks, approve or reject and escalate; the decision is recorded; nothing is sent, reversed or paid
```

Code owns every fact and number. A model proposes; code checks. The Decision Agent is shown only the pattern-checked transaction
reference, a whole-number amount and the claimed category, never the complaint text (untrusted input).

## 2. Modules (`src/resolveupi/`)

| Module | Role |
|---|---|
| `agents/intake.py`, `agents/intake_model.py` | Intake Agent and its Sarvam prompt |
| `evidence.py`, `lookup.py` | Evidence gathering and the three read-only lookups over the JSON mock systems in `data/mock/` |
| `rules.py` + `rules/rules.json` | Deterministic rule engine; no rule is marked current |
| `agents/decision.py` | The one Decision Agent: `decide(llm, claim, evidence, rules, received_date)` and `validate()` (PR 72's root-cause, reversal, delay and grounding checks ported in) |
| `agents/communication.py` | Reply drafts only |
| `orchestrator.py` | Chains the steps, records `steps`, counts calls; `pipeline.py` is the thin adapter used by the `decision_pipeline` evaluation architecture |
| `baseline.py` | Single-agent baseline for comparison (never run against a real Anthropic key) |
| `web.py` | Stdlib HTTP server: site, `/api/*`, Supabase token check, rate limit, size limits, role gate |
| `serverless.py` + `api/index.py` + `vercel.json` | The same API on Vercel (environment variables only; sign-in cannot be off; no mock models; held-out complaints and `eval_truth/` not bundled) |
| `store.py` | Saves one whole investigation in one transaction through the restricted backend login; sanitized `database_error` log lines; `diagnose()` |
| `decisions.py` | Officer decisions and audit history written/read **as the signed-in officer** through Supabase REST (row-level security decides); `RoleGate` |
| `ocr.py`, `llm.py`, `config.py`, `vocab.py`, `mock_models.py`, `supabase_client.py` | Image text, model clients (Sarvam, OpenAI-compatible, Claude), settings, shared vocabulary, scripted stand-in models, an older PostgREST read helper (see audit: unused by the app) |

## 3. API (all JSON; every route except `/api/health` and `/supabase-config.js` needs a Supabase sign-in)

| Route | Who | Notes |
|---|---|---|
| `GET /api/health` | anyone | which parts are configured; `auth` is `required` in production |
| `GET /api/cases` | active staff | the 40 synthetic dev complaints (text and metadata only, no labels); held-out 20 listed only with `--include-heldout` locally |
| `POST /api/case` | active staff | run the full pipeline; with a database also saves it and returns `run_id` |
| `POST /api/intake`, `/api/draft-reply`, `/api/ocr` | active staff | single steps |
| `GET /api/runs`, `/api/runs/<id>` | staff and auditors | saved investigations (database mode) |
| `POST /api/runs/<id>/decision` | officer, senior officer, admin | recorded as the caller; the database refuses overrides by plain officers |
| `GET /api/runs/<id>/audit` | auditors, admins | the database shows audit rows only to them |
| `GET /api/db-status` | admin | sanitized connection test |

"Active staff" means an active `officer_profiles` row (roles `officer`, `senior_officer`, `admin`; `auditor` read-only). A Google or
email sign-up alone is refused with 403. The local JSON-only mode (no `--db`) keeps the older rule: any signed-in user.

## 4. Data and database

- Synthetic data only: 60 labelled cases (40 dev, 20 held out; ADR 0004), mock records for all 60 in `data/mock/`, labels in `eval_truth/`.
- Supabase project `bgmttidrjcdedffcidjs`: six migrations (`supabase/migrations/`) applied; schemas `public`, `mock_bank`, `private`; row-level
  security; roles `anon`, `authenticated`, `resolveupi_agent` (no login) and the login `resolveupi_backend` (credentials only in `.env` and
  Vercel environment variables). The 40 dev complaints and their mock records are loaded; **held-out data and labels are not in the database**.
  The database refuses non-synthetic complaints, a "sent" reply draft, edits to audit rows and officer decisions, and compensation that no rule calculated.
- The agents still read the **JSON mock systems**, not the database's `mock_bank` copy. The database stores what the agents produced.
- Design and validation: `docs/design/database/`; ADR 0010 (psycopg optional).

## 5. Deployment

- Production: Vercel project `finagent-ai-isp2026-website`, root directory = repository root, `main` deploys to production, branches to previews.
  Environment variables (Preview and Production): `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `SARVAM_API_KEY`, `RESOLVEUPI_BACKEND_DSN`.
- Static site from `website/`; all `/api/*` and `/supabase-config.js` are rewritten to one Python function (`api/index.py`, 60 s limit).
- Sign-in: Supabase email and Google. Redirect URLs include the production address.
- Known weaker points on Vercel: the per-client rate limit is in memory per instance; a live case (Intake, Decision with a retry, reply with a retry) can approach the 60 s limit.

## 6. Local backups
- JSON-only demo: `python tools/run_web.py` (no `--db`), or `--mock --no-auth` for scripted models.
- Database mode: `python tools/run_web.py --db --sarvam` with the `.venv` (psycopg) and `RESOLVEUPI_BACKEND_DSN` in `.env`.

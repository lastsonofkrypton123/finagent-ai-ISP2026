# Repository audit after the production deployment (22 Dec 2026)

Read-only audit of `main` at `a977d66` (PR 76), the four local worktrees and the remote branches. **Nothing was deleted, discarded or
changed except by this documentation PR.** Counts come from `git`; statements about production come from the owner's report or from
the checks named.

## 1. Local worktrees

| Worktree | Branch | State | Genuinely unmerged work? |
|---|---|---|---|
| `C:\dev\finagent-ai-ISP2026` | `db/initial-schema` (at `38222a2`) | 8 modified files, uncommitted | **No.** The five code/website files differ from the merged inbox commit `d3f7f02` in two lines only (the Trust page test count, 227 versus 257). `LOG.md`, `README.md` and `SESSION_HANDOVER.md` hold older versions of text now on `main`. Also holds git-ignored `.env` and `results/` (eight real dev-run files from 19 to 20 Dec, the only record of the live runs): keep both. |
| `C:\dev\finagent-ai-ISP2026-db` | `main` (`a977d66`), now `docs/post-deployment-audit` | untracked `docs/planning/DECISION_AGENT_COMPARISON.md` (now included in this PR) | No |
| `C:\dev\finagent-ai-ISP2026-int` | `integrate/decision-validation` (`a06c064`) | clean | No: an ancestor of `main` |
| `C:\dev\finagent-ai-ISP2026-inbox` | `integrate/db-backed-workflow` (`a513967`) | clean, has a git-ignored `.env` and `.venv` | No: merged by PR 76 |

Safe to remove later, **only when the owner decides**: the `-int` and `-inbox` worktrees (all their commits are on `main`). The original folder
should be kept until its `results/` and `.env` are copied somewhere safe.

## 2. Remote branches

Merged into `main` (every commit is an ancestor, nothing to recover): 32 branches including `integrate/*`, `db/schema-only`, the `issue-*` and `wireframe-*` branches and `claude/adoring-keller-78p92p`.

Not ancestors of `main`, with what is actually left:

| Branch | Date | What it holds | Verdict |
|---|---|---|---|
| `mcp-readonly-tools` | 16 Dec | **Read-only MCP server and FastMCP client** (`mcp_server.py`, `mcp_client.py`, `tools.py`, `investigation.py`, `review_cli.py`, an older `decision.py` and `lookup.py`), 30 files, evidence screenshots, tool cards, two ADRs | **Genuinely unmerged and not yet integrated.** Duplicates `lookup.py` and `decision.py`; its ADR numbers 0008 and 0009 collide with the merged ones; adds the `fastmcp` dependency (conflicts with ADR 0002 unless decided). See the MCP item in `REMAINING_TASKS.md`. |
| `claude/modest-shannon-6414ei` | 19 Dec | **Proposed ADR 0010 (Communication Agent drafts only, never sends)** | Genuinely unmerged. Its number now collides with the merged ADR 0010 (psycopg); renumber to 0011 before merging. |
| `claude/inspiring-ptolemy-rsa76n` | 19 Dec | 8 commits: first Evidence module, orchestrator, Intake prompt port, `multi_agent` registration, live re-run notes | **Superseded duplicate.** `evidence.py`, `orchestrator.py`, `intake_model.py` and `multi_agent` are on `main` in later form. Keep for history; its LOG text records the 26/40 and 40/40 re-test results. |
| `claude/sweet-thompson-avbxuz` | 18 Dec | First live complaint box and an older `site/` | **Superseded** by `website/` and `web.py`. |
| `claude/compassionate-cray-2rzqgl` | 16 Dec | `forecast.py` (TimesFM) | Off-topic; not for `main`. |
| `claude/intake-prototype-throwaway` | 15 Dec | A throwaway HTML prototype ("not for main") | Keep as is. |
| `db/initial-schema` | 20 Dec | The three database commits | **Superseded** by PR 74 (same content, conflicts resolved); PR 73 closed, branch kept as requested. |
| `claude/handover-prompt-update-…`, `hopeful-albattani`, `peaceful-lovelace`, `quirky-cannon`, `sarvam-communication-agent-…`, `sarvam-prompt-fixes-…` | 15 to 17 Dec | one commit each | Merged earlier by pull request (36, 49, 51, 52, 53, 54, squash or rebase, hence "not ancestors"); nothing to recover. |

Open pull requests: none (PR 69, 75 and 76 are merged; 73 closed as superseded).

## 3. Duplicate or dead implementations

- **MCP branch versus `main`:** two lookup layers and two Decision implementations exist across the branches; only the `main` ones are tested and wired. Do not merge the branch wholesale.
- `src/resolveupi/supabase_client.py` (an 18 Dec PostgREST read helper) is used only by its own test; the app now uses `store.py` and `decisions.py`. Candidate for removal, not removed here.
- `src/resolveupi/pipeline.py` (`DecisionPipeline`) is intentionally a thin adapter for the `decision_pipeline` evaluation architecture; it shares the Evidence, rule-planning and Decision code, so it is not a second implementation.
- `website/entrance.html` is the older 18 Dec page, kept on purpose.

## 4. Outdated documentation found (fixed in this PR unless noted)

- `README.md`, `SESSION_HANDOVER.md`: described the unified pipeline and database workflow as in a pull request / on feature branches; test counts 158, 216, 254, 257 and 275; "no application code uses [the database] yet"; "Public deployment (prepared, not deployed)".
- `docs/planning/IMPLEMENTATION_PLAN.md`: "No implementation code exists yet" (status line now corrected; the plan text itself is a dated planning record and is left as written).
- `PROJECT_CONTEXT.md`: had no section on what is built and deployed.
- `docs/architecture/CONTEXT.md`: glossary lacked Run, Officer decision, Active officer.
- `docs/planning/DECISION_AGENT_COMPARISON.md`: now carries a status line (Option A was chosen and merged).
- **Not fixed here (would change the deployed application, which this PR must not):** the Trust page says "257 automated tests" and "when this page was last updated (20 Dec 2026)"; `website/data/results.json` is from 20 Dec. There are 293 tests now. See `REMAINING_TASKS.md`.
- **Not fixed (needs the team):** ADR 0001 still says four agents (ADR 0009 changed it; ADRs are not rewritten, only superseded); wireframes 03 to 05 and the deck show the older design; the "two-member" wording in `docs/products/research/FINAL_VERIFIED_RESEARCH.md`.

## 5. Facts checked on 22 Dec 2026
- `origin/main` is `a977d66`; 293 tests pass on it (also with the `.venv`).
- Production `/api/health` answers 200 with `auth: required`; `/api/cases`, `/api/runs`, `/api/db-status` and `POST /api/case` answer 401 without a token; `/.env` and `/src/...` answer 404.
- Database (read-only counts through the backend login): 14 saved runs (1 mock, 13 live-model), 3 `approved` and 2 `rejected_escalate` officer decisions, 40 complaints (all `dev`). That is the owner's testing; which role made each decision was not checked.
- The owner reported a completed manual production workflow test and a presentation; these were **not** independently verified here.

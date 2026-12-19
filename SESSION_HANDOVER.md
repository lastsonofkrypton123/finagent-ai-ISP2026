# SESSION_HANDOVER.md

Last updated: 19 December 2026.
Read `CLAUDE.md`, `PROJECT_CONTEXT.md` and `LOG.md` too. Update this file and `LOG.md` at the end of every session.

## Current status
- **Final project: ResolveUPI AI** (UPI Dispute Resolution Agent). Team: Rudra Mehta (`lastsonofkrypton123`), Aryan Patel (`aryanp8-gif`), Ahmad (`ahmadm1506`). Repo: https://github.com/lastsonofkrypton123/finagent-ai, branch `main`.
- Design phase complete on 14 Dec 2026: ADRs 0001 to 0007 and `IMPLEMENTATION_PLAN.md`. **No code has been written.** The first task is in `IMPLEMENTATION_PLAN.md` section 11.

## Completed
- 19 Dec 2026: **wired Decision into `evaluation/run_eval.py`** as architecture `decision_pipeline` (`python -m evaluation.run_eval --architecture decision_pipeline`). New `src/resolveupi/pipeline.py` (`DecisionPipeline`) runs a raw complaint through a **code stand-in for Intake** (reference by pattern; category only when the text says the customer did not make the payment), the three lookups, then `decide`. The results file notes this is not the full multi-agent design and has no Communication step. 174 tests pass; in mock mode with `--allow-mock` it scores 40/40 on dev (plumbing only, we wrote both sides). Not done: no live run; the stand-in claim category is much cruder than a real Intake, so a live score would understate or distort Decision; the held-out guard applies as for the baseline; the held-out set was not run. Uncommitted.
- 19 Dec 2026: built the **Decision Agent** (`src/resolveupi/agents/decision.py`, `ScriptedDecisionModel` in `mock_models.py`, `tests/test_decision.py`; 171 tests pass). Input is only the Claim's reference, received time and claimed category plus the three lookup results (never the complaint text). Code first works out which records are missing or conflict, picks the rule and calculates the amount with the rule engine (`build_facts`); the model then chooses a root cause and action from the fixed vocabulary with a short explanation; code rejects any answer with an out-of-vocabulary value, evidence ID not in the facts, rule or amount that differs from the rule result, or a non-escalation when a record is missing or conflicting. One retry with the reason, then human review (as Intake). Output matches the baseline's recommendation fields minus the reply draft, plus `reasoning`. Mock-mode plumbing check: the scripted model matches all 40 dev labels (we wrote both, so it proves plumbing only). **Not done:** no live model run and no real prompt tuning (needs API credits or `LLM_PROVIDER=sarvam`); not in an orchestrator, `ARCHITECTURES` in `run_eval.py` or any screen; the Evidence module (ADR 0009, still proposed) does not exist, so `build_facts` does the missing/conflict checks itself as a stand-in; Intake is not wired in (tests use a stand-in claimed category); unauthorised-transaction cases get no rule result because the Claim does not carry days-to-report; not reviewed by the team. **Finding for ADR 0009's open question:** on the dev cases the scripted logic is fully deterministic code that reproduces every label, so Decision may be mostly code; a real model has not been compared. Uncommitted.
- 18 Dec 2026: **rebuilt `website/index.html` as the ResolveUPI AI product page** (the earlier "XYZ Bank" page, merged in PR 67, was the wrong subject). Same pinned scroll animation, now: dawn street, the doors swing open (a crack on load, fully on scroll, light spills on the steps), then the three mock record systems joined by one transaction reference, then the officer's case file with Escalate and Officer approves. Sections: how it works (six steps), safeguards, prototype status, footer. Single self-contained file, no external requests. Checked in headless Chromium at 1440 and 390 px wide: no console errors. Content is taken from the repo's design: the figures shown are "3 mock systems", "60 synthetic cases" (ADR 0004) and "0 money moved by the agent" (design rule); no performance, price, competitor or regulation-currency claims. The building is an illustration with no bank name. The "View on GitHub" link points to the session repo (`lastsonofkrypton123/finagent-ai-ISP2026`). Does not use Supabase. The user said they will send changes later. Uncommitted.
- 18 Dec 2026: built `website/index.html`, a single self-contained marketing page for the placeholder "XYZ Bank", modelled on a bakery page the user supplied (pinned scroll animation, same fonts and layout). The AI-generated film of the original was replaced by a hand-drawn SVG scene (street, bank, vault door, dial). No external requests, no Supabase, no login. Checked in headless Chromium at desktop and 390 px wide: no console errors. All names, address, hours and services are placeholders, not a real bank or offers. Not part of the officer app; team has not seen it. Uncommitted.
- 18 Dec 2026: allowed `wiqzkmlbdxyvbkzzhxyo.supabase.co` in the personal cloud environment `finagent-ai-ISP2026` (at the user's request) and ran the Supabase helper live. The host is reachable and the URL and key are accepted, but `select('todos')` returned HTTP 404 (PGRST205: table `public.todos` not in the schema cache), so **no rows have been read** and no table has been created. Which table ResolveUPI AI would use, and an ADR for Supabase's role, are still undecided. Uncommitted (records only).
- 18 Dec 2026: added a stdlib-only Supabase (PostgREST) read helper `src/resolveupi/supabase_client.py`, Supabase fields in `config.py`, placeholders in `.env.example`, and `tests/test_supabase_client.py` (158 tests pass, fake transport only). The user pasted a Next.js quickstart; we did not add Next.js, npm or `@supabase/*` packages (ADR 0002). Real URL and publishable key are in the local git-ignored `.env`. **Live call not verified**: `wiqzkmlbdxyvbkzzhxyo.supabase.co` is blocked by this environment's network. No ADR yet for Supabase's role; no `todos` table checked. Uncommitted.
- 18 Dec 2026: updated documents to match **proposed** ADR 0009 (team has not agreed): the "filled by" labels and the not-built note in wireframes 03, 04 and 05 (HTML, and the three PNGs re-taken), `docs/design/wireframes.md`, and `docs/planning/IMPLEMENTATION_PLAN.md` (diagram, ADR index with a 0009 row marked proposed, folder tree, M3, roadmap, open items). The plan still says ADR 0001 stands until the team agrees. **Not updated:** the deck (four-agent slide), `PROBLEM_BRIEF.md`, README, ADR 0001 itself. If the team rejects ADR 0009, these edits must be reverted. Uncommitted.
- 18 Dec 2026: drafted **ADR 0009** (`docs/decisions/0009-evidence-is-a-deterministic-module-not-an-llm-agent.md`), status **proposed**: Evidence becomes a plain code module, not an LLM agent, following the instructor's point (reported to us, not in writing). Would leave three LLM agents (Intake, Decision, Communication). **Team has not agreed.** If accepted, still to update: deck (four-agent slide), `IMPLEMENTATION_PLAN.md`, "filled by: Evidence Agent" labels in wireframes 03 to 05 and `wireframes.md`. ADR 0001 not edited. Open: whether Decision is also mostly code; whether the course expects every component to be called an agent. Uncommitted.
- 18 Dec 2026: installed two design skills at project scope in `.claude/skills/`: **Hallmark** (`npx skills add nutlope/hallmark --agent claude-code`; recorded in `skills-lock.json`) and **Impeccable** (skill files copied from its GitHub repo, because `impeccable.style` is blocked by this environment's network). Impeccable's engine binary and design hook are NOT set up (engine downloads from the blocked host on first use; hook not installed to avoid changing settings). Neither skill has been run; Hallmark's install security audit was skipped. Reload the session to see `/hallmark` and `/impeccable`. Not yet used on any wireframe or screen.
- 17 Dec 2026: Communication prompt tightened after reviewing 7 Hindi/Gujarati drafts (PR 52 and 53, merged): drafts may not mention recommendations, refunds, compensation amounts, record mismatches, missing records, root causes or other internal findings, and add no reassurance beyond "under review" and "the bank will update you". Re-run of 5 Hindi and 2 Gujarati drafts is clean. Still pending: native-speaker review of tone; the dev set has no Gujarati complaints (Gujarati drafts used Hindi complaints with language `gu`); the agent is not in the orchestrator, evaluation or any screen; ADR on Sarvam's role.
- 17 Dec 2026: Communication Agent (`agents/communication.py`) drafts customer replies via Sarvam, with a number check and a `tools/draft_reply.py` demo; 152 tests pass. Recommendation input is the dev answer key (stand-in). No screen shows it yet (case view is wireframe only). Needs native-speaker review of Hindi/Gujarati drafts and an ADR. Uncommitted.
- 17 Dec 2026: Sarvam AI chat added as an optional provider (`SarvamLLM`, `LLM_PROVIDER=sarvam`, model `sarvam-105b`), plus `tools/sarvam_hello.py`; live call works, 147 tests pass. Not wired into any agent; needs a team decision (ADR) on its role. Uncommitted.
- 16 Dec 2026: built static, non-interactive wireframes `docs/design/wireframe-case-view-conflict.html` and `-missing-record.html` (grey-box case view, one per example case). Illustrative content, not agent output. Team has not reviewed it or the wireframes.md open questions. The static pages are uncommitted (user said not to commit, push or merge); commit 4a24bfc on the branch holds the earlier interactive version, which the working tree deletes.
- 17 Dec 2026: rewrote `docs/design/wireframes.md` to match the six numbered wireframes (01 login to 06 decision recorded); lists what is not drawn (evaluation dashboard, missing-record case, Approve/Escalate pop-ups). Team has not reviewed. Uncommitted.
- 16 Dec 2026: drafted `docs/design/wireframes.md` (officer screens, agent-to-region mapping, open questions). Team has not reviewed it. Next: answer its open questions, then build a throwaway HTML wireframe of the case view. Not committed.
- 16 Dec 2026: reorganised the repo into `docs/` at the user's request: `IMPLEMENTATION_PLAN.md` and `TODO.md` to `docs/planning/`; `PROBLEM_BRIEF.md`, `ideas.md` and `research/` to `docs/products/`; `CONTEXT.md` to `docs/architecture/`; the retro and `rules/README.md` (now `rules-README.md`) to `docs/engineering/`. Links updated in README, PROJECT_CONTEXT, PROBLEM_BRIEF, IMPLEMENTATION_PLAN and `rules/rules.json` notes. **Not updated:** `CLAUDE.md` (its structure section and the `ideas.md` mention still use old paths; needs the user's go-ahead) and older LOG/handover/retro entries (they record old paths). `ideas.md` was moved, contents unchanged.
- 16 Dec 2026: moved the ADRs (0001 to 0008) from `docs/adr/` to `docs/decisions/` at the user's request; `docs/adr/` no longer exists. Links updated in README, PROJECT_CONTEXT and IMPLEMENTATION_PLAN. Older LOG, handover and retro entries still say `docs/adr/` because they record what was true then.
- 16 Dec 2026: created empty subfolders `docs/architecture`, `docs/planning`, `docs/engineering`, `docs/decisions`, `docs/products`, `docs/design` (each with a `.gitkeep`), at the user's request. Not yet committed. Open question: `docs/decisions/` may overlap with `docs/adr/`; nothing moved.
- 16 Dec 2026: issue 9 (`python -m evaluation.run_eval`, token counting, held-out guard) done. M2 now waits only on #10 (live baseline run: needs API key and Console credits, plus current model prices for cost).
- 16 Dec 2026: issue 8 (`evaluation/metrics.py`) done. Remaining in M2: #9 (`run_eval.py`, needs cost recording) and #10 (live baseline run, needs API key and credits).
- 16 Dec 2026: issue 7 (single-agent baseline, vocabulary, scripted mock model) done. Live mode untried; cost tracking missing (issue 9).
- 16 Dec 2026: issue 5 (60 labelled cases, complaints, mock records for all 60, `eval_truth/`) done. M1 issues 1 to 5 are complete. The answer key still needs review by Aryan and Ahmad. Held-out cases (`TXN2026EVL...`) must not be used for tuning.
- 16 Dec 2026: issue 4 (rule engine `src/resolveupi/rules.py`) done. Remaining M1 issue: #5 (60 labelled cases and ground truth).
- 16 Dec 2026: issue 3 (`rules/rules.json`, five rules, none marked current) done. Team should check the flagged gaps (day type, liability cap mapping, dates) against the RBI texts.
- 16 Dec 2026: issue 2 (read-only lookup functions, four statuses) done in `src/resolveupi/lookup.py`.
- 16 Dec 2026: issue 6 (`config.py`, `llm.py` with mock mode) done; live API call untested until a key and credits exist.
- 15 Dec 2026: 5 milestones and 25 issues created on GitHub. Issue 1 (mock banking data, 40 dev cases) done in pull request 26, awaiting review and merge; scenario mix not yet reviewed by the team.
- Group Formation Google Sheet (stated by user).
- PowerPoint presentation (stated by user).
- Session 01 (ideas, competitor research, tag `session-01`).
- Automated source verification of 157 sources; reports in `C:\dev\source-verification\`.
- `PROBLEM_BRIEF.md`, `research/`, README and LOG updated; three-member team and collaborator access confirmed (both teammates have write access).
- Memory system: `CLAUDE.md`, `PROJECT_CONTEXT.md`, this file.

## Pending
- Review and merge pull request 26 (issue 1); then issues 2 to 25 per the milestones. Aryan to review the scenario mix in `data/mock/`.
- **400-word independent reflection** (written by the team without AI; confirm required format and deadline: course rule is before 9:30 AM next class day).
- Submit Session 02 on Google Classroom, create and push tag `session-02` (does not exist yet; the user must ask for it).
- **Manual source verification:** started, incomplete. Re-read the saved workbook before reporting counts. Start with scanned NPCI circulars (IDs 51, 52, 26, 17, 54, 9, 18, 28, 16) and RBI AI guidance (ID 11); check currency of RBI/2019-20/67.
- **TA approval of the automated verification approach: not confirmed.** Ask the TA; do not claim approval.
- GitHub Student Developer Pack: deferred.
- Confirm the role split and Ahmad's surname; update README when known.
- Validate hypotheses by talking to target institutions (pain, buyer, budget, price).
- Decide how to handle the "two-member" wording in `research/FINAL_VERIFIED_RESEARCH.md` (left unchanged so far).

## Latest decisions
- ResolveUPI AI is final. Pricing (pilot Rs 3 to 6 lakh; licence Rs 18 to 45 lakh) is an **unvalidated hypothesis**.
- Competitor gap is **unverified**. No regulation is stated as current without confirmation.
- Agent assists only; a human officer decides; synthetic data only.
- **14 Dec 2026:** four-agent architecture is the preferred design (ADR 0001); single-agent baseline is the comparison and fallback; deterministic work stays in code. No code written yet.
- **14 Dec 2026:** stack is Python standard library only with a plain HTML approval screen (ADR 0002). Installing packages needs asking first.
- **14 Dec 2026:** AI step uses the Claude API (Haiku first, model ID configurable, same model for both architectures; ADR 0003). Key only in a local `.env`, which is git-ignored. `.gitignore` and `.env.example` exist. The subscription does not include API access, so Console credits are needed before live runs. No `.env` created.
- **14 Dec 2026:** dataset is 60 labelled synthetic cases (30/10/10/10 by category), 40 for development and 20 held out, ground truth separate from agent data (ADR 0004). No data files created yet.
- **14 Dec 2026:** evaluation uses strict case-level accuracy as the primary metric, with component, safety, time and cost tracking, the same for both architectures (ADR 0005). The 2019 RBI circular stays "currency unverified".
- **14 Dec 2026:** compensation and deadline rules live in `rules.json`, read with the standard-library JSON module and calculated by deterministic code; the Decision Agent gets the rule and results only; gaps go to human review; same file and engine for both architectures (ADR 0006). The 2019 circular stays currency unverified and is used only in labelled demos.
- **14 Dec 2026:** role split is provisional until all three confirm: Rudra (architecture, agents, orchestration, rule engine, integration, GitHub); Aryan (dataset, labels, mock systems, lookup tools); Ahmad (approval interface, Communication Agent, evaluation, dashboard). Shared work and whole-project understanding for all. Recorded in README and PROJECT_CONTEXT. Ahmad's surname still not recorded.
- **14 Dec 2026:** mock systems are `core_banking.json`, `upi_switch.json` and `npci_status.json`, joined by one transaction reference. Read-only standard-library lookup functions return explicit statuses and evidence IDs. Conflicts and gaps are never resolved. Ground truth is separate. No agent can change records or move money (ADR 0007).
- **Open mismatches (to discuss before editing):** PROBLEM_BRIEF one agent vs deck four agents; pricing (pilot/licence vs Rs 20 per case); deck names Falcon, UnifyApps and M2P as competitors, brief says unverified and excludes M2P.

- **15 Dec 2026 (Intake Agent):** design recorded in ADR 0008 and `CONTEXT.md` (glossary). Intake extracts a quoted Claim only; no tools; nulls for gaps; one retry on a failed quote check, then human review; missing transaction reference, several transactions, out-of-scope and instructions inside a complaint all go to human review; dates calculated by code; Intake scored separately. A throwaway logic prototype is on branch `claude/intake-prototype-throwaway` (not for `main`). GitHub: spec #27 and tickets #28 to #35 (all `ready-for-agent`; #28 starts first). The rest is on `claude/quirky-cannon-cjch46`, in a pull request awaiting the user's review; nothing is merged.
- **Still to do from that session:** add stated-value fields for Intake to the ADR 0004 labels (Aryan); add Intake metrics to ADR 0005 (Ahmad); decide where the prototype is kept (throwaway branch, per the prototype skill); the officer's Claim screen layout is open and belongs with Ahmad's approval screen. `docs/design.md` does not exist.

- **15 Dec 2026 (Intake implemented):** tickets #28 to #35 are implemented and committed locally (33 tests pass, mypy clean, review fixes applied), **not yet pushed**. Open: default for an unmarked mock model (team decision); issues #28 to #35 left open until the code is reviewed and merged.
- **15 Dec 2026 (retro):** done by hand (the `retro` skill is an unfinished stub outside the stable plugin); saved in `docs/retro-2026-12-15-intake-agent.md`. Its suggestions are not applied; items 1, 2 and 6 need a decision from the user.

## Next recommended steps
1. Write and submit the 400-word reflection (without AI), then submit Session 02 and ask for the `session-02` tag.
2. Split remaining manual verification three ways; save progress in the workbook; then update the disclosure in `README.md`, `PROBLEM_BRIEF.md`, `research/` and this file with real counts.
3. Ask the TA about automated verification.
4. Check the Session 03 slides/guide in `C:\dev\isp-2026-student` (pull first) for the next assignment.
5. Start the prototype per the course sequence: spec, synthetic data in realistic formats with a data note, read-only tools, rule engine with cited sources, human review screen. Use branches and pull requests as the course README directs.

## Useful commands
```powershell
cd C:\dev\finagent-ai
git status -sb
git fetch; git log --oneline --decorate -5
cd C:\dev\isp-2026-student; git pull        # instructor updates (read-only for us)
gh api repos/lastsonofkrypton123/finagent-ai/collaborators --jq '.[].login'
gh api repos/lastsonofkrypton123/finagent-ai/invitations
```
Read workbook statuses without Excel: parse `C:\dev\source-verification\Manual_Verification_Checklist.xlsx` with Python `zipfile` (column K of sheets 2 to 4 is manual status). Run Python with `-I -X utf8`.

## Key locations
- Repo: `C:\dev\finagent-ai` (`README.md`, `PROBLEM_BRIEF.md`, `PROJECT_CONTEXT.md`, `LOG.md`, `ideas.md`, `research/`).
- Verification work: `C:\dev\source-verification\` (not in git).
- Instructor repo: `C:\dev\isp-2026-student`. Original workbook: `C:\Users\RUDRA\Downloads\ISP_Session02_Source_Verification.xlsx`.

## Git state at handover
`main` with tag `session-01` at `46dc407` (never move it). Commits through `48a747f`, then the memory/handover commit. No `session-02` tag.

## To resume in a new Claude Code conversation
Open `C:\dev\finagent-ai`, let Claude read `CLAUDE.md`, `PROJECT_CONTEXT.md`, `SESSION_HANDOVER.md`, `LOG.md`, then say what you want to do next. No credentials are stored anywhere in these files.

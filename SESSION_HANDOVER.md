# SESSION_HANDOVER.md

Last updated: 16 December 2026.
Read `CLAUDE.md`, `PROJECT_CONTEXT.md` and `LOG.md` too. Update this file and `LOG.md` at the end of every session.

## Current status
- **Final project: ResolveUPI AI** (UPI Dispute Resolution Agent). Team: Rudra Mehta (`lastsonofkrypton123`), Aryan Patel (`aryanp8-gif`), Ahmad (`ahmadm1506`). Repo: https://github.com/lastsonofkrypton123/finagent-ai-ISP2026 (the repository was renamed; the old `finagent-ai` URL redirects), branch `main`.
- Design phase complete on 14 Dec 2026: ADRs 0001 to 0007 and `IMPLEMENTATION_PLAN.md`. **No code has been written.** The first task is in `IMPLEMENTATION_PLAN.md` section 11.

## Session 4 update (16 December 2026): MCP work on branch `mcp-readonly-tools` (committed locally, not pushed)
- The "no code has been written" line above is out of date. Existing: `decision.py` (Decision Agent), and now `lookup.py`, `tools.py`, `mcp_server.py` with 3 read-only MCP tools (`lookup_transaction`, `build_evidence_timeline`, `recommend_action`), `.mcp.json`, `requirements.txt` (`fastmcp==4.2.10`, in a git-ignored `.venv`), ADR 0008 (exception to ADR 0002) and `docs/mcp/tool_cards.md`.
- Run tests: `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m unittest discover -s tests -t .` (60 pass after the hardening review; system Python skips the server tests).
- `recommend_action` has no rule engine: it passes `{"status": "missing"}`, so deadline and compensation are empty and every case escalates. Replace with `rules.py` results when ADR 0006 is implemented. Case card has no complaint data yet.
- **Waiting on the user:** approval to merge and push (not done); the coordinated integration with `origin/main` (see update 3). The MCP work was committed locally on `mcp-readonly-tools` on 16 Dec 2026; nothing pushed; remote unchanged. `.mcp.json` approval is per user in Claude Code.
- **Hardening review (16 Dec, later):** the live MCP checks (7 of 7) passed first. Then: reference check re-reviewed (regex was already strict; the schema length limit was removed because it echoed rejected text, so over-long input now returns `invalid_reference`); malformed or poisoned evidence records (missing fields, free-text `evidence_id`) are now failed sources; `uncertainty` is always filled when "model flagged uncertainty" is raised; **DEEMED is no longer mapped to pending** (no spec or verified research defines it): it stays `deemed` and is escalated as insufficient evidence. New file `tests/test_hardening.py` (16 tests); 60 tests pass in total. See ADR 0008 and `docs/mcp/tool_cards.md`.
- **Restart the MCP server** (reconnect in `/mcp`) before live-testing again: a running server still has the old code.
- **Still open:** the real meaning of DEEMED (to be checked against NPCI/RBI sources); rule engine; live-LLM prompt-injection test; DEEMED vs PENDING between switch and NPCI is now flagged as a status mismatch (conservative).
- Untracked files from earlier work (`presentation/`, `thread_tokens.py`, `docs/agents/`, `src/resolveupi/decision.py`, decision tests) and the modified `CLAUDE.md` were left untouched.

## Session 4 update 2 (16 December 2026): standalone FastMCP client (committed locally, not pushed; branch `mcp-readonly-tools`)
- New: `mcp_client.py`, `investigation.py`, `review_cli.py`, `tests/test_mcp_client.py`, `tests/fixtures/fake_servers.py`, ADR 0009, `docs/evidence/screenshots/` (3 screenshots plus README). `.gitignore` now excludes `results/` and `.playwright-mcp/`. 77 tests pass in `.venv`.
- Run the demo: `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m resolveupi.review_cli` (optional `--ref TXN2026DEV0001`, `--log <file>`). Officer choices are appended to `results/review_log.jsonl`; this file is local, editable, not tamper-proof, not production-grade.
- Product talks to the data only through MCP; packs with a wrong safety flag are rejected, not fixed; no server means no recommendation.
- Still open: rule engine, real meaning of DEEMED / code DE, live LLM, HTML approval screen, `.mcp.json` approval, remote name mismatch, approve commit/merge/push.

## Session 4 update 3 (16 December 2026): demo accepted, pre-commit review (committed locally, not pushed)
- The user ran the CLI and accepted it: DEV0004, Escalate, DEMO-OFFICER-01, audit record with `executed_financial_action: false`. 80 tests pass.
- **Repository name:** `finagent-ai` and `finagent-ai-ISP2026` are one repository; GitHub redirects the old name. `origin` uses the new name. Docs that say `finagent-ai` are stale but still resolve. `C:\dev\finagent-ai-ISP2026` is an old second clone of the same remote (at an old commit).
- **MERGE BLOCKER (needs a separate, coordinated effort with the team, not done today):** `origin/main` is 29 commits ahead (issues 2 to 9, intake agent). Overlapping files: `src/resolveupi/lookup.py`, `src/resolveupi/__init__.py`, `tests/test_lookup.py`, `tests/__init__.py`, `.gitignore`, `LOG.md`, `SESSION_HANDOVER.md`. Also: their ADR 0008 (intake agent) collides with our ADR 0008 and 0009 numbering; their `data/mock/*.json` changed (our tests use DEV0001/0003/0004 and the old hashes); their `vocab.py` and `rules.py` use a different root-cause and action vocabulary than our `pack_contract.py` / `decision.py`. Resolve in a rebase or merge on a separate step, with the team.
- **MCP connection and approval status:** the user reported that both MCP servers (ResolveUPI, 3 tools; Playwright, 25 tools) were connected and tested in their own Claude Code sessions. In the session that wrote this commit, both servers were available and their tool calls worked (ResolveUPI lookup, timeline and recommendation on TXN2026DEV0001; Playwright opened pages and took screenshots). Earlier in the day `claude mcp list` showed `.mcp.json` as "Pending approval"; that approval is stored per user and project in Claude Code, not in the repository, and it was not re-checked here. A teammate who pulls `.mcp.json` must approve it themselves.
- Unrelated pre-existing changes (not part of the MCP work): `CLAUDE.md` edit, `presentation/`, `thread_tokens.py`, `docs/agents/`, `decision.py` and its tests (earlier uncommitted work that the MCP code depends on).

## Completed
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
gh api repos/lastsonofkrypton123/finagent-ai-ISP2026/collaborators --jq '.[].login'
gh api repos/lastsonofkrypton123/finagent-ai-ISP2026/invitations
```
Read workbook statuses without Excel: parse `C:\dev\source-verification\Manual_Verification_Checklist.xlsx` with Python `zipfile` (column K of sheets 2 to 4 is manual status). Run Python with `-I -X utf8`.

## Key locations
- Repo: `C:\dev\finagent-ai` (`README.md`, `PROBLEM_BRIEF.md`, `PROJECT_CONTEXT.md`, `LOG.md`, `ideas.md`, `research/`).
- Verification work: `C:\dev\source-verification\` (not in git).
- Instructor repo: `C:\dev\isp-2026-student`. Original workbook: `ISP_Session02_Source_Verification.xlsx` in the user's Downloads folder (full path omitted).

## Git state at handover
`main` with tag `session-01` at `46dc407` (never move it). Commits through `48a747f`, then the memory/handover commit. No `session-02` tag.

## To resume in a new Claude Code conversation
Open `C:\dev\finagent-ai`, let Claude read `CLAUDE.md`, `PROJECT_CONTEXT.md`, `SESSION_HANDOVER.md`, `LOG.md`, then say what you want to do next. No credentials are stored anywhere in these files.

# Log

## Session 1 (10 December 2026)

**Built:**
- Team repository: public `finagent-ai` on GitHub, created after changing teams (left the previous team's repository and removed its local copy; the instructor's repository was not affected)
- Setup: Git, GitHub CLI, Python and Claude Code; cloned the instructor's course repository; GitHub noreply email set for commits
- README: project overview written in Word and converted to `README.md`, committed and pushed
- Ideas: explored Payments and Disputes workflows; three idea cards in `ideas.md` (Chargeback Intelligence Agent, UPI Dispute Resolution Agent, Mule Account Investigation Agent), plus competitor research done in Claude.ai and recorded via Claude Code

**Stuck on:**
- The difference between the instructor's course repository and our team repository
- Managing the repository change after switching teams
- A missing global Git email
- Claude.ai and Claude Code having separate contexts, and moving the competitor research from the browser into Claude Code
- Telling verified competitor capabilities apart from unsupported AI-generated claims
- Saving the Word draft on the Desktop instead of the folder the guide requires

**Decided:**
- Finance area: Payments and Disputes
- Project (provisional): ResolveUPI AI, the UPI Dispute Resolution Agent
- Use synthetic banking and transaction data only
- Keep human approval for any financial decision
- Mark unverified competitor and regulatory claims instead of presenting them as fact
- Plan for a three-member team (provisional)

## Session 2 (11 December 2026)

**Built:**
- Source verification of the Session 02 research workbook (157 source groups, three agent ideas): URLs checked, claims compared to the source text, and quotes validated automatically. Result: 90 Verified, 30 Partially Verified, 5 Unsupported, 21 Requires Manual Review, 11 Inaccessible
- Reports from that work: a final verified research report and a ResolveUPI AI evidence summary, now copied into `research/`
- A manual verification checklist workbook (Excel) to split the remaining checks between teammates
- `PROBLEM_BRIEF.md`: the four faculty questions, target customers, proposed solution, differentiation, technical feasibility and human oversight
- README updated for the selected project and three-member team

**Stuck on:**
- Several official RBI and NPCI documents could not be read automatically (scanned PDFs, blocked downloads), so some rules rest on secondary summaries
- Some draft or older rules had been presented as current in earlier research and had to be corrected or excluded
- Separating verified evidence from vendor claims and our own assumptions

**Decided:**
- ResolveUPI AI is provisionally our project, for a three-member team
- Manual verification has started but is not complete; no source is recorded as manually confirmed in the saved checklist workbook, so none is claimed as such
- Rules are not presented as currently applicable without confirmation (the 2019 turnaround circular needs a currency check; the 2026 liability amendments take effect on 1 January 2027)
- The competitor gap is unverified
- Pilot price (Rs 3 to 6 lakh) and annual licence (Rs 18 to 45 lakh) are unvalidated business hypotheses
- The agent only assists; a human bank officer makes every final decision

## Session 2, continued (12 December 2026)

**Built:**
- Finalised the three-member team (Rudra Mehta, Aryan Patel, Ahmad) in README and PROBLEM_BRIEF.md; confirmed both teammates have write access to the repository
- Project memory and handover system: `CLAUDE.md`, `PROJECT_CONTEXT.md`, `SESSION_HANDOVER.md`

**Status:**
- Automated source verification completed; manual verification started but incomplete; TA approval of the automated approach not confirmed
- Group Formation Sheet and PowerPoint completed; GitHub Student Developer Pack deferred; 400-word reflection pending

**Decided:**
- ResolveUPI AI confirmed as the final project
- End every working session by updating `SESSION_HANDOVER.md` and `LOG.md`

## Session 3 (14 December 2026)

**Built:**
- Architecture decision recorded as ADR 0001 (`docs/adr/0001-four-agent-architecture-with-single-agent-baseline.md`): four agents as the preferred design, single-agent baseline and fallback, deterministic work in ordinary code
- Grilling session started on the development plan; one question asked at a time
- Concluded the grilling session. Reviewed ADRs 0001 to 0007 for contradictions. Wrote `IMPLEMENTATION_PLAN.md` (architecture, ADR index, folder structure, dependencies, sequence, milestones M1 to M5, day-wise roadmap 14 to 24 December, blockers, inconsistencies, first task). Updated README, PROJECT_CONTEXT and SESSION_HANDOVER. No code written.
- Secrets check on tracked files: no API keys or tokens found. `.env` does not exist.
- Left untracked on purpose: `presentation/` (team deliverable; publication needs a team decision) and `thread_tokens.py` (personal laptop tool)

**Flagged, not yet changed (to discuss before any edit):**
- `PROBLEM_BRIEF.md` describes one LLM agent; the deck describes four agents
- Pricing: `PROBLEM_BRIEF.md` gives pilot and licence ranges; slide 7 gives Rs 20 per resolved case
- Competitors: slide 6 names Falcon, UnifyApps and M2P; `PROBLEM_BRIEF.md` says no verified vendor and excludes M2P

**Decided:**
- Four-agent architecture is the main design; the single-agent baseline is the comparison and fallback
- Build order: synthetic data, mock systems, deterministic lookup tools, rule engine, then baseline, then four agents
- Competitor and pricing claims stay marked unverified and unvalidated until checked
- Stack: Python standard library only, plain HTML approval screen, no UI framework (ADR 0002)
- AI model: Claude API, Haiku first with a configurable model ID; same model for baseline and four-agent design; key in a git-ignored `.env`; mock mode (ADR 0003)
- Created `.gitignore` (before any secret file) and `.env.example` with placeholders only; no `.env` exists yet
- Confirmed: the Claude subscription does not include API access; separate Console credits are needed (Max, Ultra and Team plans include some API credits)
- Dataset design: 60 labelled synthetic cases (30 straightforward, 10 incomplete, 10 conflicting, 10 ambiguous); 40 for development, 20 held out; ground truth kept separate from agent-readable data (ADR 0004). No data files created yet
- Evaluation: strict case-level accuracy (root cause, action and escalation all correct) as primary metric, with per-component accuracy, evidence grounding, rule and compensation accuracy, missed and unnecessary escalations, time, cost and unauthorised-action attempts; same criteria for both architectures; 2019 circular marked currency unverified (ADR 0005)
- Rules: a separate `rules.json` with IDs, categories, deadlines, amounts, sources, dates and currency status; deterministic code calculates; the Decision Agent gets the rule and results, not its own interpretation; missing or unclear rules go to human review; the same file and engine for both architectures (ADR 0006)
- Roles (provisional until all three confirm): Rudra on architecture, agent development and orchestration, rule engine, integration and GitHub; Aryan on dataset, labels, three mock systems and lookup tools; Ahmad on approval interface, Communication Agent, evaluation and dashboard. Testing, debugging, documentation, source verification and presentation are shared. Ahmad's surname is not assumed. Recorded in README and PROJECT_CONTEXT
- Mock systems: three JSON files (`core_banking.json`, `upi_switch.json`, `npci_status.json`) joined by one transaction reference; read-only standard-library lookup functions with explicit statuses (success, missing, invalid reference, simulated failure), timestamps, source IDs and evidence IDs; conflicts and gaps are kept, never resolved; ground truth separate; no agent can modify records or move money (ADR 0007)

**Stuck on:**
- Blockers (IMPLEMENTATION_PLAN.md section 8): Console API credits; regulatory verification (2019 circular currency, unread NPCI circulars); documentation and presentation mismatches (section 9); role split not yet confirmed by all three; manual verification and TA approval still open.

## Session 3, continued (15 December 2026)

**Built:**
- Created 5 GitHub milestones (M1 to M5, from `IMPLEMENTATION_PLAN.md` section 6) with 5 issues each (issues 1 to 25); suggested owners are named in each issue and remain provisional
- Issue 1: synthetic mock banking data for the 40 development cases in `data/mock/` (core banking, UPI switch, NPCI status, joined by `txn_ref`, with source and evidence IDs, deliberate gaps and conflicts), a schema README and `tests/test_mock_data.py` (4 tests pass). Opened as pull request 26 on branch `issue-1-mock-banking-data`

**Decided:**
- The mix of scenarios in the mock data was chosen by the assistant and has not been reviewed by the team; Aryan (suggested owner) should review it
- Ground-truth labels are not in the mock files (issue 5)


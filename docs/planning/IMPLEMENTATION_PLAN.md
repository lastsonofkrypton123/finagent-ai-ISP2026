# IMPLEMENTATION_PLAN.md: ResolveUPI AI

Status: planning complete on 14 December 2026. **(Update, 22 Dec 2026: this is a dated planning record. Code now exists, is merged and is deployed; see `docs/architecture/CURRENT_ARCHITECTURE.md` and `docs/planning/REMAINING_TASKS.md`. ADR 0001's four agents were changed to three by ADR 0009.)** At the time of writing, no implementation code existed. This plan consolidates the agreed decisions in `docs/decisions/0001` to `0007`. Where a decision is still open, or two documents disagree, this file says so rather than choosing.

## 1. Final architecture

```
Customer complaint
        |
        v
+--------------------------------------------------------------+
|  Orchestrator (ordinary Python code, not AI)                 |
|  - runs the steps in fixed order                             |
|  - checks every handoff; stops a case if a check fails       |
|  - keeps the audit log                                       |
+--------------------------------------------------------------+
   |            |                 |                    |
   v            v                 v                    v
Intake      Evidence          Decision            Communication
Agent       module            Agent               Agent
(AI)        (code, no AI;     (AI, gets case      (AI, drafts
            runs the three    + timeline +        reply and note
            lookups)          rule results)       only)

Evidence as a code module is ADR 0009, adopted by Rudra on 19 December 2026 and pending confirmation by Aryan and Ahmad.
   |            |                 |                    |
   |            v                 v                    |
   |     Lookup functions   Rule engine (code)        |
   |     (read-only code)   rules/rules.json          |
   |            |                                     |
   |     core_banking.json                            |
   |     upi_switch.json                              |
   |     npci_status.json                             |
   v                                                  v
                    Human approval screen (plain HTML)
                    approve / edit / escalate / reject
                                  |
                                  v
                     The bank's own system acts (not us)
```

- **Preferred design:** a multi-agent system (ADR 0001 said four agents; ADR 0009, adopted by Rudra and pending teammate confirmation, makes Evidence a code module, which leaves three LLM agents: Intake, Decision and Communication). ADR 0001 is partly superseded; its baseline and deterministic-code parts stand.
- **Baseline and fallback:** one AI agent on the same data, lookups, rules and evaluation (ADR 0001, ADR 0005).
- **Deterministic work is code, not AI:** retrieving records, joining on the transaction reference, applying rules, calculating deadlines and compensation, handoff checks, the audit log (ADR 0001, ADR 0006).
- **AI model:** Claude API, Haiku first, model ID set in configuration, same model for both architectures (ADR 0003).
- **Human control:** agents never reverse, credit, debit, compensate, send messages or close cases. A human officer approves every action (ADR 0007, presentation slide 5).

## 2. Decisions (ADR index)

| ADR | Decision | Status |
|---|---|---|
| 0001 | Four agents as preferred design; single-agent baseline as comparison and fallback; deterministic work in code | Agreed; the four-agent part is partly superseded by 0009 (pending teammate confirmation) |
| 0002 | Python standard library only; plain HTML approval screen; no UI framework | Agreed |
| 0003 | Claude API; Haiku first, configurable model ID; same model for both architectures; key only in a git-ignored `.env`; mock mode | Agreed (Console credits still needed, see blockers) |
| 0004 | 60 labelled synthetic cases: 30 straightforward, 10 incomplete, 10 conflicting, 10 ambiguous; 40 for development, 20 held out; English, Hindi and Hinglish | Agreed |
| 0005 | Strict case-level accuracy as the primary metric; per-component, evidence, rule, escalation, time, cost and unauthorised-action tracking; same criteria for both architectures | Agreed |
| 0006 | Rules in `rules/rules.json`, calculated by deterministic code; Decision Agent gets rule and results only; missing or unclear rule goes to human review | Agreed |
| 0007 | Three JSON mock systems joined by one transaction reference; read-only lookup functions with explicit statuses and evidence IDs; no agent can change records | Agreed |
| 0009 | Evidence gathering is a deterministic code module, not an LLM agent; supersedes only the "four agents" part of ADR 0001 | **Adopted by Rudra 19 Dec 2026; pending Aryan and Ahmad** |

Ground rules that apply throughout:
- Synthetic data only. No real customer or bank data.
- The 2019 RBI circular (RBI/2019-20/67) is **currency unverified**. It may be used only in labelled synthetic demonstrations, never presented as a current obligation.
- Competitor and pricing claims are **unverified** and **unvalidated** respectively. They are not used as established facts.
- Ground-truth labels are stored apart from the mock systems and the agents' inputs, and no agent code may read them.

## 3. Folder structure (proposed)

```
finagent-ai-ISP2026/
├── README.md, PROJECT_CONTEXT.md, LOG.md, SESSION_HANDOVER.md   (existing)
├── docs/products/PROBLEM_BRIEF.md, ideas.md, research/          (moved 16 Dec 2026)
├── docs/planning/IMPLEMENTATION_PLAN.md, TODO.md                (moved 16 Dec 2026; this file)
├── CLAUDE.md                                                    (existing, unchanged)
├── .gitignore                                                   (exists)
├── .env.example                                                 (exists; placeholders only)
├── .env                                                         (local only, never committed; not yet created)
├── docs/decisions/0001 ... 0007                                       (ADRs)
├── rules/
│   └── rules.json                              (rules with ID, category, deadline, amount, source, dates, currency status)
├── data/
│   ├── mock/
│   │   ├── core_banking.json                   (agent-readable)
│   │   ├── upi_switch.json                     (agent-readable)
│   │   └── npci_status.json                    (agent-readable)
│   └── cases/
│       ├── complaints_dev.json                 (40 complaints, agent-readable input)
│       └── complaints_eval.json                (20 held-out complaints)
├── eval_truth/                                 (ground truth; NOT readable by agents)
│   ├── labels_dev.json
│   └── labels_eval.json
├── src/resolveupi/
│   ├── config.py          (reads .env with the standard library; model ID; mock flag)
│   ├── lookup.py          (three read-only lookup functions; shared by both architectures)
│   ├── rules.py           (rule engine: loads rules.json, calculates deadlines and amounts)
│   ├── llm.py             (Claude API call via urllib; mock responses when MOCK_LLM=1)
│   ├── evidence.py        (code module, no LLM, ADR 0009, not yet built: runs the three lookups, flags agree / conflict / missing)
│   ├── agents/
│   │   ├── intake.py
│   │   ├── decision.py
│   │   └── communication.py
│   ├── baseline.py        (single-agent version on the same tools and rules)
│   ├── orchestrator.py    (fixed pipeline, handoff checks, audit log)
│   └── approval_server.py (http.server serving the approval page and recording decisions)
├── web/
│   ├── approval.html      (human approval screen)
│   └── dashboard.html     (evaluation results)
├── evaluation/
│   ├── run_eval.py        (runs baseline or multi-agent on a chosen case set)
│   └── metrics.py         (strict case-level accuracy and component metrics)
├── results/               (run outputs; generated, can be deleted)
└── tests/
    ├── test_lookup.py
    ├── test_rules.py
    ├── test_orchestrator.py
    └── test_metrics.py
```

Rules for the structure:
- `eval_truth/` is never imported by anything under `src/`. A test checks this.
- The `eval` case set is run only after development is frozen.
- `presentation/` and `thread_tokens.py` stay where they are. They are not part of this plan's commit (see blockers).

## 4. Dependencies

- **Python 3.12** (installed on this laptop).
- **No pip packages.** Tests use `unittest`. HTTP uses `urllib` and `http.server`. JSON and `.env` loading are hand-written with the standard library.
- **Claude API** access needs an API key and Console credits (blocker B1).
- If a package is ever needed, ask first (CLAUDE.md rule).

## 5. Implementation sequence

Each step builds on the last and can be tested before the next starts:

1. Mock data schema and one example per system with one transaction reference (Aryan).
2. Lookup functions with the four statuses: success, missing, invalid reference, simulated failure (Rudra).
3. `rules.json` and the rule engine, tested with the 2019 circular marked currency unverified (Rudra).
4. The 60 labelled cases and ground truth, kept apart (Aryan, with Ahmad checking label format).
5. Config and `llm.py` with mock mode, so everything runs without API access (Rudra).
6. Single-agent baseline on the 40 development cases, plus `metrics.py` (Rudra for baseline, Ahmad for metrics and dashboard).
7. Multi-agent design (Intake, Decision, Communication plus the Evidence module) and the orchestrator, with handoff checks, on the same tools and cases (Rudra).
8. Approval screen and audit log (Ahmad), wired to the orchestrator.
9. Held-out evaluation, run once for each architecture on the 20 unseen cases (whole team).
10. Freeze, fix, rehearse, final documentation (whole team).

## 6. Milestones and completion criteria

**M1 Foundation (14 to 16 December).** Done when:
- The three mock files exist and share a transaction reference for every case in the development set.
- Each lookup returns one of the four statuses. Tests cover all four.
- `rules.json` has every field from ADR 0006. The rule engine returns a result for valid inputs and flags for missing or ambiguous rules.
- 60 cases and their labels exist; ground truth is in `eval_truth/` only.
- Tests pass with `python -m unittest`.

**M2 Baseline (16 to 19 December).** Done when:
- The single-agent baseline runs end to end on all 40 development cases, in mock mode and in live mode.
- `run_eval.py` writes a results file with the metrics from ADR 0005.

**M3 Multi-agent design (19 to 21 December).** Done when:
- Intake, the Evidence module, Decision and Communication run through the orchestrator on the 40 development cases.
- Every handoff is checked. A failed check stops the case and sends it to human review.
- The multi-agent results use the same tools, rules and metrics as the baseline.

**M4 Approval and dashboard (21 to 22 December).** Done when:
- A human can approve, edit, escalate or reject each recommendation. The decision is logged.
- The dashboard shows both architectures side by side.
- Development is frozen at the end of 22 December.

**M5 Final evaluation and freeze (23 to 24 December).** Done when:
- Each architecture is run once on the 20 held-out cases. Results are recorded as they are, with no tuning afterwards.
- Demo rehearsal is complete. Documents match the agreed decisions and the open items are stated plainly.

## 7. Day-wise roadmap (14 to 24 December 2026)

| Day | Rudra | Aryan | Ahmad |
|---|---|---|---|
| Mon 14 | Confirm plan with team; create folder skeleton; draft `rules.json` (2019 circular marked unverified) | Draft mock JSON schema and one example case | Draft approval-screen layout and label format |
| Tue 15 | Lookup functions with four statuses; tests | Mock JSON for development cases 1 to 20 | Ground-truth label format; check Hindi and Hinglish complaint style |
| Wed 16 | Rule engine and tests | Mock JSON for development cases 21 to 40; held-out cases 41 to 60 started | Start `metrics.py` |
| Thu 17 | `config.py` and `llm.py` with mock mode | Finish held-out cases and labels in `eval_truth/` | Continue `metrics.py` with tests |
| Fri 18 | Single-agent baseline (mock mode) | Check data joins and conflicts; fix gaps | Approval-screen skeleton |
| Sat 19 | Intake agent and Evidence module; orchestrator | Check lookup results against labels | Connect approval screen to stored case data |
| Sun 20 | Decision and Communication agents; handoff checks | Support testing | Approval actions and audit log |
| Mon 21 | Multi-agent runs on development cases | Check failures against labels | Dashboard with both architectures |
| Tue 22 | Fixes; development freeze at end of day | Check results | Dashboard polish; freeze approval screen |
| Wed 23 | Run held-out evaluation once for each architecture | Verify evaluation data | Record results; check dashboard |
| Thu 24 | Final integration; documents; submit | Final docs and data note | Final demo and presentation alignment |

Shared throughout: testing, debugging, documentation, source verification, and each member reading the whole project. Every working session ends with updates to `SESSION_HANDOVER.md` and `LOG.md`, as CLAUDE.md requires.

The roadmap fits the slide 9 plan (test bench first, then agents, then evaluation, then freeze). It is tight. If M3 slips, the baseline stays the deliverable and the multi-agent results are reported as partial. The schedule is a risk, not a promise.

## 8. Blockers

| ID | Blocker | Who | What unblocks it |
|---|---|---|---|
| B1 | Claude API credits. The Pro subscription does not include API access. Max, Ultra and Team plans include some credits. | Rudra | Set up Console credits; live runs wait until then. Mock mode lets development continue. |
| B2 | Regulatory verification: the 2019 RBI circular's currency is unchecked; NPCI circulars are scanned and unread; RBI AI guidance is unread; 2026 compensation figures are press reports only. | All three | Read the RBI and NPCI primary documents; record the result in `rules.json` and the research files. |
| B3 | Documentation and presentation mismatches (section 9). | All three | Team decision on each item; then update the brief and deck together. |
| B4 | Role split not confirmed by all three members. Ahmad's surname is not recorded. | All three | Each member confirms; Ahmad supplies his surname if he wants it recorded. |
| B5 | Manual source verification is incomplete. TA approval of the automated approach is not confirmed. | All three; TA | Finish checklist; ask the TA. |
| B6 | `presentation/` and `thread_tokens.py` are not committed. `thread_tokens.py` reads Claude Code chat logs on this laptop and is a personal tool, so it stays out of the repo. The presentation files are the team's deliverable and need a decision on whether to publish them in a public repo. | Team | Decide; not part of this commit. |
| B7 | Course deliverables: the 400-word reflection (written without AI) is pending; `session-02` tag not created; submission deadline before 9:30 AM on the next class day. | All three | Write, submit, and tag as the user asks. |
| B8 | The second approver threshold of Rs 10,000 is our setting, not a finding. | Rudra | Team agrees the value; it is configurable. |

## 9. Inconsistencies (documented, not resolved)

These are not settled. Each needs a team decision before any document changes.

1. **Agent design.** `docs/products/PROBLEM_BRIEF.md` section 6 was updated on 19 December 2026 to the three-agent design and the baseline. The deck and ADR 0001 describe four agents, with the single agent as the baseline; ADR 0009 (adopted by Rudra, pending teammates) makes Evidence a code module, leaving three LLM agents, and the deck needs the same change. If the team rejects ADR 0009, only the architecture-specific wording (brief section 6, ADR 0001 note, ADR index, Evidence module labels) is reconsidered, not the unrelated documentation corrections.
2. **Pricing.** `docs/products/PROBLEM_BRIEF.md` gives monthly plans of Rs 10,000, Rs 30,000 and Rs 75,000 or more (revised 24 December 2026). Slide 7 gives Rs 20 per resolved case, and the plans charge Rs 5 per additional investigation. All are unvalidated hypotheses. No bank has been interviewed.
3. **Competitors.** Slide 6 names Falcon (MerlinFX/DisputeFX), UnifyApps and M2P as the closest competitors. `docs/products/PROBLEM_BRIEF.md` says no verified source identifies a vendor selling this product, and it excludes M2P. The competitor gap is unverified. The deck's claims about vendors are the vendors' own.
4. **Ombudsman awards.** Slide 2 gives awards up to Rs 3 lakh for time and harassment and Rs 30 lakh for consequential loss. `docs/products/PROBLEM_BRIEF.md` cites only the Rs 3 lakh figure (E20). The Rs 30 lakh figure needs a source check.
5. **"Validated" rules.** ADR 0001 says deterministic code applies "validated banking rules". ADR 0006 says rules must be marked with their currency status, and the 2019 circular is currency unverified. Here "validated" means the code's behaviour has been tested against the source text. It does not mean the rule is confirmed as current law. The wording in ADR 0001 should be tightened.
6. **Decision Agent inputs.** Slide 4 says the Decision Agent receives the Case Card and the timeline. ADR 0006 adds the rule and calculation results. This is an addition, not a conflict, but the slide should show it.

## 10. Open items (not yet agreed)

- Whether only the Evidence step (the module, ADR 0009) may call the three banking lookups, and which tools each other agent gets. Proposed in the discussion, not yet confirmed. Until confirmed, the rule is that no agent can change records (ADR 0007).
- Exact fields and formats of the mock JSON files. Decided in step 1.
- Exact dashboard layout. Decided by Ahmad in M4.
- Whether the presentation files are published in the repo (B6).

## 11. Exact first implementation task

**Create `data/mock/core_banking.json`, `upi_switch.json` and `npci_status.json` with one example record each under one transaction reference, then write `src/resolveupi/lookup.py` with three read-only lookup functions that return one of four statuses (success, missing, invalid reference, simulated failure), and `tests/test_lookup.py` to cover all four statuses.**

Owner: Rudra for the lookup code; Aryan for the JSON examples. This should be the first code written, after the team confirms the plan.

# Officer screens: wireframe description (draft)

Status: **draft for team review, 16 December 2026.** Written by the assistant from the existing code and ADRs; no screen has been agreed or built. Owner of the real screen: Ahmad (provisional role split). Synthetic data only.

## 1. Purpose and rules

The officer screens are the only part of ResolveUPI AI a person uses. Rules every screen must follow:

- **A human officer makes every final decision.** There is no "auto-resolve" or "send" control anywhere. The agent never reverses a transaction, moves money or messages a customer (README, ADR 0007).
- **Show gaps and conflicts as they are.** A missing record, a failed lookup or two records that disagree are shown, never smoothed over (ADR 0007).
- **Show the labels the code attaches.** The 2019 RBI circular rules are `currency unverified`, calendar days are an assumption, and the 2026 compensation rule is `blocked`. The rule engine returns these as `labels` and `reasons`; the screen must display them next to the result (ADR 0006).
- **Plain HTML, standard library, no UI framework** (ADR 0002). Keep the layout simple enough to build that way.

Agents do not get their own screens. Each agent's output is one **region** of the case view (section 3).

## 2. Screens

| # | Screen | Purpose | Priority |
|---|---|---|---|
| S1 | Case queue | See open cases, pick one | Must have |
| S2 | Case view | Review one case and decide (the main screen) | Must have |
| S3 | Decision confirmation | Confirm the officer's choice before it is recorded | Must have |
| S4 | Agent trace (panel or tab on S2) | Show which step produced what, for the Expo demo and audit | Should have |
| S5 | Evaluation dashboard | Compare the baseline with the four-agent design | Later (Ahmad) |

### S1. Case queue
Table of cases, one row each:

| Column | Source |
|---|---|
| Complaint ID | Intake metadata `complaint_id` |
| Received | `received_at` |
| Claimed category | Claim `claimed_category` (failed, pending, wrongly_debited, out_of_scope, ambiguous) |
| Amount | Claim `amount` |
| Case status | Orchestrator state: `to_evidence`, `human_review`, `recommended`, `decided` |
| Why flagged | Intake `reasons` or Decision escalation reason, if any |
| Deadline | Rule engine `deadline_date`, blank when no rule was calculated |

Controls: filter by status (default: needs review first), open a case. Escalated and human-review cases sort to the top and are visibly marked.

### S2. Case view (main screen)
One page with five regions, top to bottom. The first four are filled by the agent or code named in the right column.

| Region | What the officer sees | Filled by |
|---|---|---|
| R1 Claim | What the customer says: transaction reference, amount, date phrase and the calculated date, claimed category, English summary. Each value sits beside its exact **quote** from the complaint. Null values show as "not stated". Flags: several transactions, instructions found inside the complaint, no transaction reference, missing fields | Intake Agent (`IntakeResult.claim`, `missing_fields`, `notes`, `reasons`, `resolved_date`) |
| R2 Evidence | Three side-by-side cards: core banking, UPI switch, NPCI status. Each shows the lookup **status** (success, missing, invalid_reference, simulated_failure), the record fields, timestamp, source ID and evidence ID. A banner appears when records conflict (for example amount or status differs) and when a record is missing. Mismatches against the Claim are marked | Evidence Agent over `lookup.py` (`LookupResult`) |
| R3 Rule check | Rule ID, source name and link, deadline date, days of delay, compensation amount and type. The result status (`calculated`, `human_review`, `blocked`, `no_rule`), the `currency_status`, and every `label` and `reason` in a clearly visible box | Rule engine (`RuleResult`), plain code, no model |
| R4 Recommendation | Root cause and recommended action in the fixed vocabulary (`vocab.py`), shown with readable names; an **escalate** marker; the evidence IDs the recommendation cites, each clickable to the card in R2 | Decision Agent (baseline: `final` answer) |
| R5 Customer reply draft | Editable text box with the draft reply, marked **DRAFT: not sent**. Shows the language | Communication Agent (baseline: `customer_reply_draft`) |

R6, the **decision bar**, is fixed at the bottom of the case view:
- **Approve** the recommendation as shown.
- **Edit** (opens root cause, action, compensation and reply for change; the edit is recorded as an override).
- **Escalate** to a senior officer, with a required reason.
- **Return for more evidence** is not offered unless the team decides the agent may request it (open question 3).

Approve is disabled while the case has any unresolved blocking flag (conflicting records, `blocked` rule, Intake `human_review`) unless the officer ticks "I have reviewed this flag" for each. This keeps the officer's attention on exactly the hard cases.

### S3. Decision confirmation
A short summary of what will be recorded: officer's choice, final root cause and action, compensation amount if any, reply text, and a note that **recording a decision does not move money or send anything**; those steps happen outside this prototype. One confirm button, one cancel.

### S4. Agent trace
Collapsible panel on S2, one row per step in order: Intake, each lookup, rule evaluation, Decision, Communication. Each row shows what went in, what came out, attempts and retries, and any refused tool request or failed check (counted as unauthorised attempts in ADR 0005). Purpose: audit, and showing at the Expo that four agents were involved while the officer works on one screen. Text only; no diagram.

### S5. Evaluation dashboard (later)
Fed by `results/` files from `python -m evaluation.run_eval`. Side-by-side baseline and four-agent: strict case-level accuracy (primary), component accuracy, missed and unnecessary escalations, unauthorised attempts, time, cost (only where recorded). Must show the "mock runs excluded" note and must never show held-out results before the `--final` run. Not part of the officer's daily work, so it is a separate page.

## 3. Agent-to-region mapping

| Agent or code | Region | Needs a screen of its own? |
|---|---|---|
| Orchestrator | Case status on S1; steps on S4 | No |
| Intake Agent | R1 | No |
| Evidence Agent | R2 | No |
| Rule engine (code) | R3 | No |
| Decision Agent | R4 | No |
| Communication Agent | R5 | No |

## 4. Walkthroughs to check the layout against
Design S2 so it works for each group in the dataset (ADR 0004), not only the clean case:

1. **Straightforward:** all three records agree, rule calculated, recommendation clear. Officer approves quickly.
2. **Incomplete:** one record is `missing`. R2 shows the gap, R4 says escalate with missing evidence, R5 may be empty.
3. **Conflicting:** two records disagree. R2 shows the conflict banner, no compensation calculated, Approve blocked until the flag is reviewed.
4. **Ambiguous:** category is unclear. R1 shows the ambiguity, R4 escalates, the officer decides the category.
5. **Intake problem:** no transaction reference or hidden instructions in the complaint. The case lands in `human_review` with R2 to R5 empty and a clear "why".

## 5. What exists and what does not

| Needed by the screens | State today |
|---|---|
| Claim, with quotes and flags | Built (`agents/intake.py`), tested with canned outputs only |
| Lookup results | Built (`lookup.py`) |
| Rule results and labels | Built (`rules.py`) |
| Recommendation, evidence IDs, reply draft | Only in the single-agent baseline (`baseline.py`); the Decision and Communication agents do not exist yet |
| Evidence Agent, Orchestrator | Not built |
| Case status values, officer decision record, override record | Not designed; new data the screen needs |
| Officer decision storage | Not designed; decide where it is kept (a local JSON file is consistent with ADR 0002) |

## 6. Open questions for the team
1. Is the case queue needed for the Expo, or is a single case picker enough?
2. Where is the officer's decision stored, and what does an override record contain?
3. May the officer send a case back to the agent for more evidence, or only approve, edit or escalate?
4. Should the reply draft appear in English only, or in the customer's language (Intake handles Hindi and Hinglish)?
5. Does the screen show the 2019-circular currency warning as a banner on every compensation result, or only in R3? Suggested: both.
6. Layout choice for R1 to R5: single scrolling page (suggested), or tabs? A throwaway HTML wireframe with two or three variants would settle this.

## 7. Next step
Team reviews this file and answers section 6. Then build a throwaway HTML wireframe of S2 from it, using real synthetic cases from `data/cases/` and `data/mock/`. Ahmad builds the real screen after one layout is chosen.

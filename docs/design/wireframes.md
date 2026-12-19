# Officer screens: wireframe description (draft)

Status: **draft for team review, updated 17 December 2026.** Written by the assistant from the existing code and ADRs; no screen has been agreed or built. Owner of the real screens: Ahmad (provisional role split). Synthetic data only. "XYZ Bank" and its logo are placeholders.

## 1. The wireframes

Six wireframes, numbered in the order the officer meets them. Each is an HTML page with a PNG screenshot next to it. Records on the pages are real synthetic data from `data/`; the Claim text, recommendations, rule results and the officer's edit are **illustrative**, because the Decision and Communication agents, the Evidence module and the Orchestrator are not built. (Evidence as a plain code module rather than an LLM agent is proposed in ADR 0009 and not yet agreed by the team.)

| # | Wireframe | Case shown | Files |
|---|---|---|---|
| 1 | Officer login | none | `01-wireframe-login` |
| 2 | Case queue | eight dev cases | `02-wireframe-case-queue` |
| 3 | Case view, with a recommendation | C-DEV-009: payment succeeded, customer says it did not | `03-wireframe-case-view-recommendation` |
| 4 | Case view, no recommendation | C-DEV-003: records conflict on the amount | `04-wireframe-case-view-conflict` |
| 5 | Case view with the confirm-decision pop-up | C-DEV-007: failed payment reversed late, officer edits the compensation | `05-wireframe-case-view-confirm-popup` |
| 6 | Decision recorded | C-DEV-007 | `06-wireframe-decision-recorded` |

**Not wireframed:** the evaluation dashboard (screen S5 below, for the team, not the officer), a case view for a **missing record** (C-DEV-001 was drawn and then removed), and the Approve and Escalate variants of the confirm pop-up. The agent trace is drawn only as a side panel on the case views.

## 2. Purpose and rules

The officer screens are the only part of ResolveUPI AI a person uses. Rules every screen must follow:

- **A human officer makes every final decision.** There is no "auto-resolve" or "send" control anywhere. The agent never reverses a transaction, moves money or messages a customer (README, ADR 0007).
- **Show gaps and conflicts as they are.** A missing record, a failed lookup or two records that disagree are shown, never smoothed over (ADR 0007).
- **Show the labels the code attaches.** The 2019 RBI circular rules are `currency unverified`, calendar days are an assumption, and the 2026 compensation rule is `blocked`. The rule engine returns these as `labels` and `reasons`; the screen must display them next to the result (ADR 0006).
- **Plain HTML, standard library, no UI framework** (ADR 0002). Keep the layout simple enough to build that way.

Agents do not get their own screens. Each agent's output is one **region** of the case view (section 4).

## 3. Screens

| Screen | Wireframe | Purpose | Priority |
|---|---|---|---|
| Login | 1 | Officer signs in | Must have |
| S1 Case queue | 2 | See open cases, pick one | Must have |
| S2 Case view | 3 and 4 | Review one case and decide (the main screen) | Must have |
| S3 Decision confirmation | 5 (a pop-up on the case view) | Confirm the officer's choice before it is recorded | Must have |
| Decision recorded | 6 | Confirm that the decision was recorded and nothing was sent | Must have |
| S4 Agent trace | side panel on 3 to 5 | Show which step produced what, for the Expo demo and audit | Should have |
| S5 Evaluation dashboard | not drawn | Compare the baseline with the multi-agent design | Later (Ahmad) |

### Login (wireframe 1)
- **Officer ID** and **password** fields, a **Sign in** button, and "Forgot password?" shown in blue.
- A **language dropdown** at the top right, drawn open with English, Hindi, Gujarati and Hinglish. The list is our assumption (it follows the languages Intake and Communication handle); the team has not agreed it.
- A drawn office tower with the placeholder XYZ Bank logo as background, and a notice that it is for authorised officers and uses synthetic data.
- No login system exists. How Officer IDs are checked is not decided.

### S1. Case queue (wireframe 2)
Table of cases, one row each, with an "Open case" button:

| Column | Source |
|---|---|
| Complaint ID | Intake metadata `complaint_id` |
| Received | `received_at` |
| Language | Language hint on the complaint |
| Claimed category | Claim `claimed_category` (failed, pending, wrongly_debited, out_of_scope, ambiguous) |
| Amount | Claim `amount` |
| Case status | Orchestrator state, shown as "Needs review" or "Recommendation ready" (later "Decided") |
| Why flagged | Intake `reasons` or the Evidence, Rule or Decision problem, if any |
| Rule check | Rule engine status (`calculated`, `human_review`, `blocked`, `no_rule`) and the amount where calculated |

Above the table: counts (open, need review, recommendation ready), a status filter with "Needs review first" as the default, category and language filters, and a search box for complaint ID. Needs-review cases are listed first with a bold tag.

### S2. Case view (wireframes 3, 4 and 5)
One page with six regions, top to bottom, plus a fixed decision bar. Each region says which agent or code fills it.

| Region | What the officer sees | Filled by |
|---|---|---|
| R0 Complaint (as received) | The customer's text exactly as written, in its original language and script (Hindi in Devanagari, Hinglish in Latin script), with complaint ID, received time and language hint. A note says it is not translated or edited | Complaint channel, text unchanged |
| R1 Claim | What the customer says: transaction reference, amount, date phrase and the calculated date, claimed category, English summary. Each value sits beside its exact **quote** from the complaint; the calculated date shows its basis. Flags: missing claim fields, several transactions, instructions found inside the complaint | Intake Agent (`IntakeResult.claim`, `missing_fields`, `notes`, `reasons`, `resolved_date`) |
| R2 Evidence | Three side-by-side cards: core banking, UPI switch, NPCI status. Each shows the lookup **status**, the record fields, timestamp and evidence ID. A banner says whether records agree, conflict (the differing amounts are highlighted) or a record is missing | Evidence module (plain code, no LLM; proposed in ADR 0009) over `lookup.py` (`LookupResult`) |
| R3 Rule check | Result status, rule ID, deadline, days of delay and compensation. A bordered box lists every `label` and `reason`, including the currency warning | Rule engine (`RuleResult`), plain code, no model |
| R4 Recommendation | Root cause and recommended action in the fixed vocabulary (`vocab.py`), a status tag, and the evidence IDs the recommendation cites. **Two states are drawn:** a recommendation (wireframe 3) and **no recommendation** (wireframe 4), where the panel says why none was produced, cites nothing and the case goes to human review | Decision Agent (baseline: `final` answer) |
| R5 Customer reply draft | The draft reply, marked **DRAFT: not sent**, with the language. In the no-recommendation state it says no draft is made until there is a recommendation | Communication Agent (baseline: `customer_reply_draft`) |

The **agent trace** panel on the right lists each step in order (Intake, each lookup, rule evaluation, Decision, Communication) and shows "not run" for steps that did not happen.

**Decision bar** (fixed at the bottom):
- **Flag checklist.** Each unresolved flag has an "I have reviewed" tickbox. With no flags the bar says "No flags to review. The officer still decides."
- **Approve** is greyed out until every flag is ticked, and always greyed out when there is no recommendation to approve.
- **Edit** opens root cause, action, compensation and reply for change; the edit is recorded as an override. With no recommendation it reads **Enter my own decision**.
- **Escalate** to a senior officer, with a required reason.
- "Return for more evidence" is not offered unless the team decides the agent may request it (open question 3).

### S3. Decision confirmation (wireframe 5)
A pop-up over the dimmed case view, shown here for an **Edit** decision on C-DEV-007. It shows: a "Nothing is final yet" notice (recording a decision does not move money, reverse a transaction or send a message); the case tags; the agent's recommendation next to the officer's change, with changed fields highlighted; the required reason; the rule and its currency status; the evidence cited; the reply (draft, not sent); the flags reviewed; and **Back to case** and **Confirm decision** buttons. For Approve the comparison table drops out; for Escalate the typed reason and senior officer replace it. Those two variants are not drawn.

### Decision recorded (wireframe 6)
After confirming: a box saying the decision is recorded and that nothing was sent or paid, a table of what was recorded (decision, action, compensation and the agent's original value, reason, rule, officer, time, status "DECIDED"), and buttons to view the case or return to the queue.

### S4. Agent trace
Side panel on the case views, one row per step in order, showing what went in, what came out, attempts and retries, and any refused tool request or failed check (counted as unauthorised attempts in ADR 0005). Purpose: audit, and showing at the Expo which steps ran (three LLM agents plus code modules, if ADR 0009 is accepted) while the officer works on one screen. Text only.

### S5. Evaluation dashboard (not drawn)
Fed by `results/` files from `python -m evaluation.run_eval`. Side-by-side baseline and multi-agent (three AI agents plus the Evidence module): strict case-level accuracy (primary), component accuracy, missed and unnecessary escalations, unauthorised attempts, time, cost (only where recorded). Must show the "mock runs excluded" note and must never show held-out results before the `--final` run. Not part of the officer's daily work, so it would be a separate page. A first version was drawn and deleted at the team's request; it was never committed.

## 4. Agent-to-region mapping

| Agent or code | Region | Needs a screen of its own? |
|---|---|---|
| Complaint channel | R0 | No |
| Orchestrator | Case status on the queue; steps in the agent trace | No |
| Intake Agent | R1 | No |
| Evidence module (code, ADR 0009 adopted by Rudra, pending teammates) | R2 | No |
| Rule engine (code) | R3 | No |
| Decision Agent | R4 | No |
| Communication Agent | R5 | No |

## 5. Walkthroughs and what the wireframes cover
The case view should work for each group in the dataset (ADR 0004), not only the clean case:

| Group | What the screen must show | Drawn in |
|---|---|---|
| Straightforward | Records agree, rule calculated or none needed, recommendation clear; officer approves or edits | Wireframe 3 (C-DEV-009, no rule applies) and wireframe 5 (C-DEV-007, rule calculated, officer edits) |
| Conflicting | Records disagree; conflict banner with differing values highlighted; no rule or compensation calculated | Wireframe 4 (C-DEV-003), drawn as the no-recommendation state |
| Incomplete | One record is `missing`; the card shows the gap and has no evidence ID | **Not drawn.** A C-DEV-001 page was removed |
| Ambiguous | Category unclear; the officer decides the category | **Not drawn** |
| Intake problem | No transaction reference or hidden instructions; case lands in `human_review` with R2 to R5 empty and a clear reason | **Not drawn** |

Note: the answer key labels conflicting cases "escalate", which is itself a recommendation. Wireframe 4 shows the other state, where no recommendation exists at all (the human-review fallback). A fallback counts as escalating but is never strictly correct (ADR 0005).

## 6. What exists and what does not

| Needed by the screens | State today |
|---|---|
| Claim, with quotes and flags | Built (`agents/intake.py`), tested with canned outputs only |
| Lookup results | Built (`lookup.py`) |
| Rule results and labels | Built (`rules.py`) |
| Recommendation, evidence IDs, reply draft | Only in the single-agent baseline (`baseline.py`); the Decision and Communication agents do not exist yet |
| Evidence module, Orchestrator | Not built |
| Login and Officer ID checks | Not designed |
| Case status values, officer decision record, override record | Not designed; new data the screens need |
| Officer decision storage | Not designed; a local JSON file would be consistent with ADR 0002 |

## 7. Open questions for the team
1. Is the case queue needed for the Expo, or is a single case picker enough?
2. Where is the officer's decision stored, and what does an override record contain?
3. May the officer send a case back to the agent for more evidence, or only approve, edit or escalate?
4. Should the reply draft appear in English only, or in the customer's language (Intake handles Hindi and Hinglish)?
5. Does the screen show the 2019-circular currency warning as a banner on every compensation result, or only in the rule check? Suggested: both.
6. Is a single scrolling case view right (as drawn), or should it use tabs?
7. Which languages does the login dropdown offer, and does choosing one change the whole interface or only the reply drafts?
8. How are Officer IDs checked in the prototype?
9. What does "Enter my own decision" do when no recommendation exists, and does it need a reason?
10. Should a missing-record case, an ambiguous case and an Intake problem each get a drawn example, and should the evaluation dashboard be drawn?

## 8. Next step
Team reviews this file and the six wireframes and answers section 7. Ahmad builds the real screens after the layout is chosen.

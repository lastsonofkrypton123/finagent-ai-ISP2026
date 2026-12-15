# Decision: ResolveUPI AI

**Decided by:** Rudra Mehta, Aryan Patel, Ahmad
**Date:** 15 December 2026

Source: Roast Room quick council, 15 Dec 2026 (`verdict.md`, unchanged). Advisors are simulations built from public work. Section 1 is the council's view; section 2 is ours. They differ.

## 1. Council recommendation

**GO WITH CONDITIONS** on **Option B**, the focused Decision Agent, as the nine-day course build. Scores: **A 1.8, B 6.9, C 5.3**. Advisors: Graham, Hormozi, Buffett, Elon.

The council advised narrowing the initial prototype to one dispute type ("debited but not credited") and dropping the four-agent plan. This is a recommendation for the first prototype, not a permanent restriction.

**Strongest objection (Graham):** "A synthetic eval proves the code works. It does not prove anyone wants it."

**Why:** four agents plus simulated systems and multilingual text is too much with no customer and about nine days; the agent has only run on a mock; rules may do most of the work, so the AI must beat them.

## 2. Our team decision

Our final project is **ResolveUPI AI**, a text-based system with four specialised agents: **Intake, Evidence, Decision and Communication**. Multilingual text stays in scope. Multimodal functionality is excluded. Options A, B and C are implementation approaches to this one project.

Our immediate milestone is the Decision Agent (Option B). The four-agent architecture remains the project, subject to feasibility and evaluation results. We do not change scope or architecture because of the council. A human officer approves every recommendation; nothing executes automatically.

## 3. Assumptions (not verified)

- Known: no bank interviewed; agent never run on a real model; API access unconfirmed; synthetic data only.
- Ours: Rs 5 per minute, Rs 20 per case, 4 minutes to break even, bank volumes, willingness to pay.
- Advisor speculation: what banks trust or buy; "rules do 80%"; the 12-minute threshold.
- Competitor and regulatory research is done. Manual source verification and current regulatory applicability are pending.

## 4. First experiment

Run the 40 dev cases on a real model (council: day 3), freeze on day 6, then run the Decision Agent and the rule engine once on the same 20 held-out cases (day 7). Compare them on the conflicting and ambiguous cases.

## 5. Success criteria

- Working prototype by 24 Dec; at least 8 of 10 representative cases correct on cause, action and escalation (our proposal).
- **Margin:** the AI beats the deterministic baseline by at least 10 percentage points on conflicting and ambiguous held-out cases, with no additional unsafe recommendations. Report case counts with every percentage.
- Small data: 20 synthetic cases means one case moves the result several points. Treat results as indicative, not proof. Council advice: outsiders write or correct at least 10 of the 20.
- Traceable evidence, uncertain cases flagged, zero unauthorised financial actions.

## 6. Stop or reshape

- AI does not beat the deterministic baseline by at least 10 percentage points on conflicting and ambiguous held-out cases, or adds any unsafe recommendation: ship the rule engine and say so. Report case counts and the small-sample limits.
- No working real model by day 3: label results "mock".
- Analysts say a checklist alone solves it: reshape.
- Revisit after one analyst gives minutes per dispute and names the budget owner.

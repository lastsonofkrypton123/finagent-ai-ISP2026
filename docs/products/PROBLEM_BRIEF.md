# ResolveUPI AI: Problem Brief

**Course:** Reimagining Finance with Agentic AI, Ahmedabad University (Session 02, 11 December 2026)
**Project:** ResolveUPI AI, a UPI Dispute Resolution Agent (final selected project of our three-member team: Rudra Mehta, Aryan Patel and Ahmad)

## How to read this brief

Evidence labels match `docs/products/research/FINAL_VERIFIED_RESEARCH.md` (evidence IDs such as E41 point to its register, which has the exact URL and quote).

- **Verified (automated):** an automated check found the quoted text in the cited page. **Manual verification has started but is not complete**; no individual source is recorded as manually confirmed in the saved `Manual_Verification_Checklist.xlsx` (checked 11 Dec 2026), so none is described here as manually confirmed.
- **Reported:** a press or secondary summary, not the primary document.
- **Hypothesis:** our own unvalidated assumption. Nothing marked as a hypothesis has been tested with a customer.
- **Currency of rules was not checked.** A "verified" rule means the source says it, not that it is still in force. Rules are dated below, and none is stated as a current requirement unless the research confirms it.

## 1. The four faculty questions

### Q1. Is the pain real?

**Assessment (ours): moderate to strong at ecosystem level, weak at the level of a single bank's UPI disputes.**

- Scale: UPI carried nearly 86% of retail payment transactions in FY2025-26 per the RBI Annual Report, and about 824 million transactions a day were reported for November 2026 (E41, E42).
- Rule-driven failure cost: RBI's 2019 turnaround circular sets auto-reversal of failed UPI transfers by T+1 and a Rs 100 per day payment by the bank beyond that (E2). The Ombudsman may award up to Rs 3 lakh (E20). *Dated 2019; whether it has been amended since was not checked.*
- Enforcement: RBI has penalised a co-operative bank partly for failing to compensate failed IMPS/UPI transactions not auto-reversed in time (E45).
- Complaints (reported): RBI Ombudsman complaints rose 24.14% to 367,855 in FY25-26, with digital payments among the biggest sources (E44).
- Complexity: a UPI dispute case study describes a chain of TPAP, PSP bank, NPCI/UDIR, remitter bank, beneficiary bank and sometimes the merchant (E47).
- **Not established:** no verified source gives the number of UPI disputes handled by a bank, handling time, or cost per case. Our problem statement about slow, inconsistent manual investigation is a hypothesis to test in interviews.

### Q2. Who else solves it?

- NPCI's own dispute platform (URCS) is reported to have added auto-acceptance/rejection of chargebacks (E49) and new reason codes (E12, secondary summary of an NPCI circular that was not read). ResolveUPI would work **with** this platform, not replace it.
- UPI reason codes are public, for example 1061 "Credit Not Processed" (E50).
- **Not established:** no verified source identifies a vendor selling an agentic UPI dispute-investigation product. Our research on Mindgate, FSS, M2P and NPST was unsupported or unread and is excluded. The claim that a gap exists is **unverified** and absence cannot be proved from web pages. Direct conversations with banks and switch vendors are needed.

### Q3. Who would pay, how much, and from which budget?

- Verified facts only support who **bears the cost of failure**: banks, through delay compensation and Ombudsman awards (E2, E20). Press reports describe a coming compensation scheme (loss up to Rs 50,000, compensation up to Rs 25,000, once per lifetime), but the amounts come only from a press report, not the RBI release (E1).
- **Not established:** no verified source gives a buyer, a budget line, or a price for dispute-investigation tooling. Chargeback-vendor prices in our research are merchant-side and not comparable.
- Our price proposals are in section 3 and are **unvalidated business hypotheses**.

### Q4. Why now?

- RBI's Amendment Directions on customer liability and compensation are **future-dated: effective 1 January 2027** (E5, E6). They replace the 2017 framework from that date. We do not rely on the March 2026 draft figures.
- NPCI circular summaries report a dispute-timeline cut and new reason codes in 2026 (E12, E13). **Secondary summaries only**; the NPCI circulars are scanned PDFs and have not been read.
- AI governance: RBI issued guidance on Responsible Adoption of AI (10 Dec 2026) and Model Risk Management (3 Dec 2026) (E10, E11). Treated as **guidance**, not confirmed mandates, and their contents have not been read, so we state no specific requirement. The FREE-AI committee's 7 Sutras are recommendations (E52). The RBI Governor said human oversight should be preserved where an AI error could materially harm a customer (E51).

## 2. Regulatory position (what we may and may not say)

| Rule | How we describe it |
|---|---|
| RBI/2019-20/67 failed-transaction timelines (T+1, T+5, Rs 100 per day) | A 2019 circular, in force per its own text. Amendment or supersession **not checked**. Confirm on the RBI site before calling it a current requirement. |
| 2017 customer-liability framework | Being replaced by Amendment Directions effective 1 Jan 2027. Do not present it as the future position. |
| 2026 liability and compensation Amendment Directions | Future-dated (1 Jan 2027). Compensation amounts are press-reported only. Draft figures are excluded. |
| NPCI circulars (reason codes, timeline cut) | Secondary summaries only. Not to be stated as verified NPCI rules until read. |
| RBI AI guidance (Dec 2026) | Guidance; contents unread. |
| RuPay Operating Regulations (2012) | Likely superseded; not used. |

## 3. Target customers and business hypotheses

**Target customers (hypothesis):** mid-sized Indian banking institutions that run UPI operations and handle disputes with a modest operations team, such as co-operative banks, small finance banks and regional or smaller private banks. Possible later segments: PSP banks and TPAPs. None of these segments has been interviewed.

**Proposed pricing (UNVALIDATED BUSINESS HYPOTHESES, not market facts):**

| Plan | Proposed price | Status |
|---|---|---|
| Pilot | Rs 10,000 per month, 1,000 investigations; Rs 5 per extra one | Unvalidated hypothesis. No customer has been asked. |
| Professional | Rs 30,000 per month, 5,000 investigations; Rs 5 per extra one | Unvalidated hypothesis. No customer has been asked. |
| Enterprise | Rs 75,000 or more per month, custom volume | Unvalidated hypothesis. No customer has been asked. |

- These figures are our own proposals, revised on 24 December 2026; they replace a pilot of Rs 3 to 6 lakh and a licence of Rs 18 to 45 lakh per year. No verified source supports a price, a buyer, a budget line or willingness to pay for this product.
- The only price data in our research is for merchant-side chargeback tools in other markets and a Capterra listing for a different product category. We do not use them to justify these ranges.
- To validate: interview operations and compliance heads at target institutions, ask who owns the budget, and test the ranges against the cost of delay compensation and handling effort.

## 4. Proposed solution

ResolveUPI AI is an investigation assistant for bank operations staff handling failed, pending or wrongly debited UPI transactions. For each case it will:

1. Gather evidence from (simulated) core banking records, UPI switch logs and NPCI-style transaction status.
2. Identify the likely root cause and show the evidence it used.
3. Check the case against a configurable rule set (timelines, reason codes, compensation conditions), each rule with its source and date, and flag rules whose currency is unconfirmed.
4. Recommend a corrective action and draft a customer-friendly response.
5. Escalate low-confidence or unusual cases to a human officer.

## 5. Differentiation (hypothesis)

Our intended difference is a single workflow combining multi-source investigation, root-cause explanation, **rule checking with cited sources** and response drafting, with a human decision step. This is a design position, not a verified market gap (see Q2). The rule engine keeps rules, dates and sources visible, so a bank can update them when RBI or NPCI changes a rule.

## 6. Technical feasibility

- **Data:** synthetic transactions, simulated banking and switch logs, and fictional complaints only. No real customer or bank data.
- **Intended architecture (ADR 0009, adopted by Rudra on 19 December 2026; pending confirmation by Aryan and Ahmad):** three AI agents, **Intake** (reads the complaint and extracts the Claim), **Decision** (weighs the evidence against rule results and proposes a root cause and action) and **Communication** (drafts the customer reply). Everything deterministic is ordinary Python code, not AI: an **Evidence module** that always runs the three read-only lookups and flags records that agree, conflict or are missing, the **rule engine** for timelines and eligibility, and an **orchestrator**. Plus a case review screen for the officer and an audit trail of every step.
- **Single-agent baseline (comparison and fallback, ADR 0001):** one AI agent that chooses its own tool calls over the same lookups, rules and evaluation. The evaluation compares it with the three-agent design; if the three-agent design does not add value, the single agent is the fallback. An earlier version of this brief described only one LLM agent, and the deck still describes four agents (see Open items).
- **Build status (19 December 2026):** implemented on `main`: lookups, rule engine, baseline, evaluation, Intake and Communication agents. Not built: the Evidence module, the Decision Agent on `main` (a draft exists on the unmerged branch `mcp-readonly-tools`), the orchestrator and the approval screen. Details in `SESSION_HANDOVER.md`.
- **Why feasible for our three-member team:** the rules are explicit and testable, synthetic scenarios can cover the main failure types, and no live NPCI or bank integration is required for the prototype.
- **Evaluation plan:** a labelled set of synthetic cases with known root cause; measure root-cause accuracy, correct rule application, escalation of ambiguous cases, and reviewer time. No performance figures exist yet.
- **Risks:** realism of synthetic data; rules changing; NPCI circulars not yet read (several are scanned PDFs needing manual reading); LLM errors, handled by rules and human review.

## 7. Human oversight

- A bank officer makes every final decision. The agent **does not reverse transactions, move money, or send customer messages on its own**.
- Every recommendation shows its evidence and the rules applied, with source and date.
- Low-confidence, conflicting-evidence and high-value cases are escalated by design.
- Customer replies are drafts for officer approval.
- The officer's decision and any edits are logged for audit and for improving the agent.
- This matches the direction of RBI's reported emphasis on human oversight (E51), but the RBI AI guidance text has not been read, so we claim no compliance with it.

## 8. Open items

- **Pending teammate confirmation:** Aryan Patel and Ahmad have not yet confirmed ADR 0009 (three AI agents, Evidence as code).
- **Pending updates caused by ADR 0009:** wireframes 03 to 05 (HTML and PNG) still say "proposed ADR 0009"; the presentation deck still shows four agents including an Evidence Agent. Neither is updated yet.
- Finish manual verification of the checklist workbook, starting with the scanned NPCI circulars (IDs 51, 52, 26, 17, 54, 9, 18) and the RBI AI guidance (ID 11).
- Confirm on the RBI and NPCI sites whether the 2019 turnaround rules are current.
- Interview target institutions to test the pain, the buyer, the budget and the pricing hypotheses.
- Agree each member's role (proposed split is in README.md) and plan how the three of us divide the remaining manual verification.

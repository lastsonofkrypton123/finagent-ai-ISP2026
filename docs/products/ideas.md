# Session 1 ideas

## Idea 1
- Idea name: Chargeback Intelligence Agent
- Target user: Chargeback analyst at an Indian card-issuing bank or a merchant's bank
- Pain today: For each dispute, analysts read the card network's reason codes, merchant invoices, delivery proof and customer emails by hand, then build a response before a network deadline. Cases can be lost on procedure (wrong reason code, missing evidence, missed deadline) rather than on merit. [verify: how often cases are lost on procedure, and the deadlines for each network]
- What the agent does: Reads the dispute and every evidence document, finds the reason code that applies, checks which evidence that code requires, spots what is missing and requests it from the merchant or customer, then drafts a response with each claim linked to its document. Recommends whether to accept, contest or escalate the case, with its reasoning and a confidence level, and tracks each case's deadline.
- What a human must still decide: Whether to submit, accept or withdraw each case; anything above a set amount; and any case where the agent is unsure or the evidence conflicts
- Data: Made-up card transactions, dispute records, merchant invoices, delivery confirmations and customer emails, plus a simplified, made-up reason-code rulebook (real card network rules are licensed) [verify: which card network documentation is publicly available]

## Idea 2
- Idea name: UPI Dispute Resolution Agent
- Target user: Dispute desk analyst at an Indian bank handling UPI complaints
- Pain today: A complaint such as "money debited, not received" means checking the bank's core records, switch logs and the NPCI status separately, because the transaction's status can be unclear or differ between systems. High volume causes backlogs, and late resolution can mean compensation payments and complaints to the Ombudsman. [verify: RBI's current deadline and compensation rules for UPI failures, and NPCI's dispute process]
- What the agent does: Reads the complaint, decides which systems to query, pulls the transaction's record from each one and lines them up into a timeline, works out what happened (reversed, credited, pending or truly failed), proposes a fix (auto-reversal, request to the other bank, or reply to the customer), drafts the customer reply, and escalates cases where the records disagree.
- What a human must still decide: Approving reversals and requests to the other bank above a set amount; cases where the records disagree or look suspicious; and the final wording of replies on escalated complaints
- Data: Made-up UPI transaction logs from three simulated sources (core banking, switch and an imitation NPCI status feed) with deliberately planted mismatches, plus made-up customer complaints in English, Hindi and Hinglish

## Idea 3
- Idea name: Mule Account Investigation Agent
- Target user: Fraud monitoring analyst at an Indian bank
- Pain today: Transaction monitoring raises many alerts, and many are false alarms. For each one, analysts trace money across accounts, check account age, device and login patterns and related complaints, then write the case up. This is slow, and mule accounts can be emptied quickly. [verify: typical false-alarm rates and RBI or government expectations on mule accounts]
- What the agent does: Takes an alert, traces the money backward and forward across linked accounts, gathers account and device signals, compares the pattern with known mule patterns, ranks the alert by risk with plain-language reasons, and drafts an investigation summary with a map of the money flow. It can recommend action but never acts on an account itself.
- What a human must still decide: Whether to freeze, put a hold on or close an account; whether to report to the authorities; and whether to contact the customer. These carry legal and customer-harm consequences.
- Data: A made-up network of accounts and transactions with planted mule rings, normal look-alike activity, and imitation device and login records. No real customer data. [verify: the competition is likely crowded; check in Step 6]

---

## Provisional project selection

**Selected (provisional): Idea 2, UPI Dispute Resolution Agent**, pending agreement by all three team members.

Why:
- Potential differentiation: the competitors researched each cover only part of the workflow (see Step 6 below)
- Feasibility: it can be built and tested with synthetic data, with known failure types planted in it
- Team fit: it splits naturally into three roles for a three-member university team

Ideas 1 and 3 stay above for reference.

---

## Step 6: Competitor research

**Status:** PROVISIONAL. Idea 2 (UPI Dispute Resolution Agent) is provisionally selected, pending agreement by all three team members.
**Research date:** 10 December 2026
**Method:** Web research with Claude (claude.ai, browser). **The team has not yet personally opened and checked every competitor website.** Every competitor is marked [verify] until someone has opened its site.
**Scope note:** Every competitor statement below comes from public web pages and press coverage found during research. "Not documented" means we found no public mention of it, not that the capability is missing. No claim of absolute market uniqueness is made.

### 1. Competitors researched

#### Idea 1: Chargeback Intelligence Agent

| Competitor | Website | What it does (public) | Gaps / not documented |
|---|---|---|---|
| HCLTech [verify] | https://www.hcltech.com | Builds multi-agent chargeback systems for clients (document extraction, guideline validation) | A client project, not a product; published case studies are for European banks |
| WNS-Vuram: Card Dispute Management System [verify] | https://appmarket.appian.com/listings/card-dispute-management-system | Full dispute lifecycle from chargeback to arbitration; core banking integration; Mastercom integration | Names Visa/Mastercard but no RuPay; runs only on Appian |
| Digiqt Technolabs [verify] | https://digiqt.com | Describes an agent for evidence assembly, win-rate prediction and representment | No named bank customers or deployments |
| Global platforms (Visa DPS, Salesforce, Pega, ServiceNow, Worldline, FIS, Kore.ai) [verify] | https://www.visa.com/en-us/sites/visa-dps/dispute-management (Visa DPS) | AI-assisted dispute and chargeback workflows for issuers | Not India- or RuPay-specific in the material reviewed |

#### Idea 2: UPI Dispute Resolution Agent

| Competitor | Website | What it does (public) | Gaps / not documented |
|---|---|---|---|
| UnifyApps [verify] | https://www.unifyapps.com | UPI dispute management at a payments bank (Fino, per UnifyApps' own customer story [verify]): automated rule-based resolution with NPCI portal integration | Described as rule-based; no root-cause reasoning or customer-reply drafting documented |
| Falcon: MerlinFX [verify] | No official site found (listed in Mastercard's partner directory) | Seven AI agents inside Falcon's processing core; ReconFX and SurgeFX live at Karur Vysya Bank and Jana SFB [verify: press reports] | Dispute-resolution agent announced as "rolling out"; no details public |
| 86400 (Mobileware Technologies) [verify] | No official site found | Reconciliation engine combining switch, core banking and NPCI raw-file data (UPI, IMPS, BBPS, AePS, RuPay, NFS) | Described as still being built; it's a reconciliation tool, not an agent; no drafting of fixes or replies documented |
| M2P Recon360 [verify] | No official site found (G2 listing only) | Rule-based payment reconciliation | Reconciliation only; no dispute reasoning documented |
| NPCI: UPI Help / MyUPI / FiMI (NPCI is the payment system operator for UPI, regulated by RBI; not a vendor) [verify] | https://www.npci.org.in | Customer-facing assistant; passes extra data to issuer banks for incomplete or open payments | Customer-facing; doesn't investigate inside bank systems |

#### Idea 3: Mule Account Investigation Agent

| Competitor | Website | What it does (public) | Gaps / not documented |
|---|---|---|---|
| Clari5 (owned by Perfios) [verify] | https://www.clari5.com | Mule Detection Engine; Genie (GenAI with an "agentic AI" framework, says investigation time is cut by up to 70% [verify: vendor claim]); STR automation | Money tracing and summary format not described publicly; sold as part of a large on-premise platform |
| Bureau [verify] | https://bureau.id | Mule Score from cross-account graph, behavioural and money-movement signals; alerts ranked by risk and by links across institutions [verify: from an unpublished "dev-draft" page] | Investigation summary drafting not documented |
| Signzy: MuleShield [verify] | https://www.signzy.com | Trust Score from 200+ device, transaction and identity signals; relationship mapping | Investigation summaries not documented |
| Cashfree: Mule Sentinel [verify] | https://www.cashfree.com | Mule risk assessment at onboarding | Onboarding stage only |
| RBIH: MuleHunter.AI [verify] | https://rbihub.in | ML-based mule detection; runs inside each bank; live in 26+ banks [verify] | Detection only, no investigation |
| Innefu [verify] | https://innefu.com | Publishes on agentic investigation for financial crime | Couldn't confirm a bank investigation product |
| Datasutram [verify] | No official site found | Named in press as helping banks detect mule accounts | No product details found |

### 2. "Nobody yet does" statements (limited to competitors researched)

- **Idea 1:** Among the competitors researched, none publicly documents a chargeback agent built for **RuPay** disputes with a named Indian bank deployment.
- **Idea 2:** Among the competitors researched, none publicly documents an agent that **combines core banking records, switch logs and NPCI status to find the root cause of a UPI dispute *and* drafts both the fix and the customer reply**.
- **Idea 3:** Among the competitors researched, none publicly documents an investigation agent that **works on another system's alerts (e.g. MuleHunter.AI) and tracks RBI's timelines for holding disputed amounts** [verify: RBI timelines].

### 3. Why the UPI Dispute Resolution Agent is the strongest choice

1. **Clearest documented gap.** Each competitor covers part of the job (rule-based resolution, reconciliation, or a dispute agent that isn't live yet). None documents the full chain from evidence to cause to fix to customer reply.
2. **Fits NPCI's direction.** Reports say NPCI does not plan to install its own AI inside banks and expects banks to build their own agents that interact with NPCI systems. [verify: news reports only]
3. **Regulatory timing.** Reported new RBI rules on compensation, complaint handling and response times take effect on 1 January 2027. [verify: reported by eWEEK citing the Economic Times]
4. **Works with synthetic data.** Known failure types (debited-not-credited, deemed approved, reversal pending, duplicate debit) can be planted in the data, so every case has a known right answer to measure accuracy against.
5. **Uses public rules.** Public NPCI circulars (e.g. auto-acceptance or rejection of chargebacks based on TCC/RET) can be written directly into the agent. [verify: current circular version]
6. **Fits a three-member team:** data simulator / agent and rule engine / evaluation and reply-drafting interface.

**Why not the others:**
- Idea 1 is crowded (Visa, global CRM and workflow vendors), and we didn't find RuPay's rules published.
- Idea 3 is the easiest technically, but Clari5 (agentic investigation) and Bureau (alert ranking) already cover much of it [verify].

### 4. Proposed value proposition

> **An AI agent for Indian bank operations teams that investigates a UPI dispute across the bank's core banking records, UPI switch logs and NPCI transaction status, explains the root cause with evidence, cites the applicable NPCI/RBI rule, and drafts both the corrective action and the customer reply, with a human approving before any money moves.**

Proposed differentiators (relative to the competitors researched):
- Reasons across three data sources instead of only matching records by rules
- Explanations tied to evidence, so every conclusion points to specific log or ledger entries
- Rule-aware: cites the relevant NPCI circular or RBI turnaround-time (TAT) requirement
- Drafts both outputs (the operational fix and a plain-language customer reply)
- Human-in-the-loop approval for any reversal or credit

### 5. Claims still requiring verification

#### Competitor claims
- [ ] **All competitors:** a team member opens each website listed above and confirms the company and product exist as described
- [ ] **Falcon:** official website; whether the MerlinFX dispute-resolution agent is now live and what it does
- [ ] **86400 / Mobileware:** official website; whether the Reconciliation Engine has launched (last described as in development, Sept 2025)
- [ ] **Datasutram:** official website and product scope
- [ ] **M2P Recon360:** official product page
- [ ] **UnifyApps:** whether its UPI dispute product goes beyond rule-based resolution (e.g. reply drafting), and the Fino customer story
- [ ] **Bureau:** the alert-ranking claim comes from a "dev-draft" page that may not be published
- [ ] **Clari5 Genie:** whether it traces money across linked accounts, what its summaries contain, and the "up to 70%" claim
- [ ] **RBIH MuleHunter.AI:** the "26+ banks" figure
- [ ] **Wipro / Infosys:** whether a standalone chargeback agent product exists (not confirmed)
- [ ] **Digiqt:** whether any production deployments exist

#### Regulatory claims
- [ ] **RBI rules effective 1 January 2027** (compensation, complaint handling, response times): reported by eWEEK citing the Economic Times; confirm against the RBI circular
- [ ] **NPCI expects banks to build their own AI agents:** from news reports (Angel One, Business Standard via Vision IAS); confirm against an NPCI source
- [ ] **NPCI UDIR API specification:** check how much is publicly available (only partial references found, e.g. Oracle documentation)
- [ ] **NPCI circular on auto-acceptance/rejection of chargebacks (TCC/RET):** confirm the current version and effective date
- [ ] **RBI TAT and compensation rules for failed UPI transactions:** confirm the current applicable circular
- [ ] **RBI mule-account SOP timelines** (₹1,000 threshold, 20/10/60 days): source was a LinkedIn summary; confirm against the RBI document (relevant to Idea 3 only)
- [ ] **RuPay dispute rules:** confirm whether they are publicly available (relevant to Idea 1 only)

#### Data / realism
- [ ] Real formats of switch logs and NPCI raw files aren't public; the synthetic schema should be checked with someone working in bank or payments operations if possible

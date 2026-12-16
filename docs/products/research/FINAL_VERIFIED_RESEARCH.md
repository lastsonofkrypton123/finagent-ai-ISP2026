# Final verified research: three agent ideas

Course: Reimagining Finance with Agentic AI, Ahmedabad University. Compiled 2026-12-11 from the completed source-verification files in `C:\dev\source-verification\`. No new research was done for this report.

> **Copy for the team repository (11 December 2026).** Copied from `C:\dev\source-verification\`; the originals there are unchanged. Only the verification-status disclosure and the "not committed" notes were edited. **Manual verification has started but is not complete.** As of the last check of the saved `Manual_Verification_Checklist.xlsx` (file saved 11 Dec 2026 15:58), no individual source was recorded as manually confirmed (all 157 rows read "Not started"). Until the team records a result per source in that workbook, every source below is **automated-verified only** and none may be described as manually confirmed.

## 0. How to read this report (verification status)

- **Automated verification, with manual verification started but not complete.** Every statement below is backed by a quote that an automated check found word for word in the saved text of the cited page. The team has begun manual verification using `Manual_Verification_Checklist.xlsx`, but no individual source is recorded there as manually confirmed (saved workbook checked 11 Dec 2026: all rows "Not started"). No source is marked manually confirmed in this report. Each evidence item below therefore reads "auto-verified; manual check pending".
- **Retained:** claims supported by a validated quote in a Verified source, and only the supported portion of Partially Verified sources. **Excluded:** unsupported, inaccessible and manual-review sources and claims (listed in section 6).
- **Labels.** **[Fact]** = the source says it. **[Reported]** = a press or secondary summary, not the primary document. **[Vendor statement]** = a vendor's own claim. **[Price, not an established fact]** = a published or listed price, which is neither a market price nor an estimate of what our product would earn. **[Not established]** = we looked for evidence and the verified set has none.
- "Assessment (ours)" lines are our judgement from the verified evidence, not verified facts.
- Evidence IDs (E1, E2 ...) point to the register in section 7, which has the exact URL, the quote and any caveat.
- Evidence in this report was verified against the saved text of each page; **whether a regulation has since been amended or withdrawn was not checked**, so the table below labels every rule's currency honestly.

## 1. Regulatory currency: what may and may not be called a current requirement

| Rule | Status to state | Evidence |
|---|---|---|
| RBI/2019-20/67: failed-transaction turnaround (T+1 / T+5) and Rs 100 per day compensation | Issued 2019 (effective 15 Oct 2019 per its text). **In force per its own text; later amendment or supersession NOT checked.** Say "RBI circular of 2019", not "current rule", until confirmed on the RBI site. | E2, E3 |
| RBI 2017 customer-liability framework (zero liability within 3 working days, tiered after) | **Being revised**: Amendment Directions issued 24 Jun 2026 take effect 1 Jan 2027. Do not present the 2017 tiers as the future position. | E4 |
| RBI Amendment Directions on customer liability and compensation | **Future-dated** (effective 1 Jan 2027). The draft (March 2026) is superseded. The draft amounts (Rs 29,412 / 85%) are **excluded**; the final amounts come only from a press report (E1). | E5, E6 |
| RBI mule-account KYC Amendment Directions | **Final, future-dated**: issued 27 Nov 2026, effective 1 Jul 2027 (or earlier at the bank's choice). The draft SOP date of 1 Apr 2027 and the Sept 2026 consultation draft are **superseded**; not requirements. | E7, E8 |
| Two-factor authentication for digital payments | Compliance date 1 Apr 2026 has passed. Later amendment not checked. | E9 |
| RBI Guidance on Responsible Adoption of AI (10 Dec 2026) and Model Risk Management (3 Dec 2026) | **Guidance**, not a binding mandate as far as the evidence shows. Contents not read (the RAAI PDF is unresolved). | E10, E11 |
| NPCI circulars (OC 240/2026-27 new reason codes; dispute timeline cut 35 to 15 days) | **Secondary summaries only**; the NPCI PDFs are scanned and unread. Do not state these as verified NPCI rules until read. | E12, E13 |
| RuPay Operating Regulations v1.0 (2012) | **Likely superseded; excluded** (only its existence was verified). | n/a (excluded) |

## 2. Idea 1: Card Chargeback Intelligence Agent

### Q1. Is the pain real?

- **[Fact]** RBI reports 111.64 crore cards outstanding in India as of June 2025: 11.12 crore credit cards and 100.52 crore debit cards. [E14]
- **[Fact]** In RBI's payment-system tables the credit-card row shows volume rising from 47,741 to 60,238 (lakh transactions, per the table headers as read by the checker) between consecutive years, which the checker computed as +26.18% (the percentage is not printed in the table). [E15, E16]
- **[Fact]** RBI's fraud reporting says the number of frauds was highest under card/internet/digital payments in 2023-24 and 2024-25, but the advances category had the largest share in 2025-26. In 2024-25 card/internet frauds were 66.8% of cases by number. [E17, E18]
- **[Fact]** RBI's Ombudsman report (para 1.13) lists credit cards second, and ATM/debit cards fifth, among its top complaint categories. (The report's own appendix ranks channels differently, so cite para 1.13 only.) [E19]
- **[Fact]** Dispute-related costs set by rule: the RBI Ombudsman may award up to Rs 3 lakh for the complainant's time, expenses and harassment; RuPay arbitration filing and review fees are INR 3,000 each per transaction regardless of the disputed amount. [E20, E21]
- **[Reported (press/secondary)]** A gateway vendor's summary of an NPCI notice says a Rs 100 per day penalty applies beyond T+5 calendar days where the merchant accepts a chargeback. This is a secondary summary of a 2020 notice; its currency was not checked. [E22]

Assessment (ours): **moderate**. Card growth and card-fraud prevalence are verified from RBI sources, but no verified source gives India-specific chargeback volumes or loss figures. The NPCI/RuPay dispute circulars (ids 16 and 28) are scanned PDFs that have not been read.

### Q2. Who else solves it?

- **[Vendor statement]** Chargebacks911 describes prevention, evidence preparation and representment as a managed service rather than a self-serve tool, says its Intelligent Source Detection identifies the true source of chargebacks, and says it serves both acquirers and issuers. [E23, E24, E25]
- **[Vendor statement]** Justt is described as an AI-driven chargeback representment platform for enterprise merchants with multiple processors and high dispute volume who want fully automated representment. [E26, E27]
- **[Vendor statement]** Chargeflow states it automatically collects and enriches 1,000+ data points from multiple sources. [E28]
- **[Fact]** Pre-dispute alerts come from two separate networks: a buyer needs both Verifi and Ethoca if it takes both card brands, because they do not share data. ChargebackZero is described as a dashboard combining alerts from several card issuers. [E29, E30]
- **[Fact]** A comparison directory lists 18 chargeback-management providers. [E31]
- **[Reported (press/secondary)]** Chargebacks911 settled an FTC and Florida enforcement action in November 2023; the settlement bars it from serving merchants that combine affiliate sales and recurring supplement billing (relevant as vendor risk). [E32]
- **[Not established]** No verified source shows an India-specific, issuer-side chargeback-investigation agent. Absence cannot be proved from a page, so "nobody serves this in India" is NOT a verified claim.

### Q3. Who would pay, how much, and from which budget?

- **[Price, not an established fact]** Chargeflow: 25% per recovered chargeback and $29 per deflected alert (vendor-published rate). Justt publishes no rate, only a pay-when-we-win model. [E33, E34]
- **[Price, not an established fact]** Chargebacks911: a comparison page says it typically requires a 2-year minimum contract starting at $1,000+ per month (third-party report; the vendor does not publish a rate). [E35]
- **[Price, not an established fact]** Disputifier: 20% of won-back revenue and alerts at $17-$27.50 each (comparison page). The "$250 cap" in the original research was not supported and is excluded. [E36]
- **[Price, not an established fact]** Justt: pay-on-win, a share of recovered revenue; the rate is quoted per merchant and not public. [E37]
- **[Price, not an established fact]** Stripe India charges Rs 1,000 for each dispute received, whatever the outcome (platform fee paid by the merchant). [E38]
- **[Fact]** Payer: in these verified sources the payer is the merchant, through a share of recovered revenue or a per-alert fee. Pricing for chargeback software is described as "fairly opaque and complex" by one comparison page. [E37, E33]
- **[Not established]** No verified source identifies which budget (for example bank operations, card disputes or risk) pays for chargeback tooling at Indian issuers or acquirers, or what an Indian bank would pay.

### Q4. Why now?

- **[Fact]** Visa's VAMP programme hits merchants at a 0.9% dispute-plus-enumeration ratio in 2026. [E39]
- **[Fact]** RBI's Amendment Directions on customer liability in unauthorised electronic banking transactions take effect from 1 January 2027 (see the currency table; compensation amounts are not in the RBI release). [E5, E6]
- **[Fact]** RuPay members are told to follow the RuPay Procedural Guidelines on dispute management rules (the guideline text itself was not read). [E40]
- **[Fact]** All digital payment transactions must be authenticated by at least two distinct factors; the compliance date was 1 April 2026. [E9]

## 3. Idea 2: UPI Dispute Resolution Agent (ResolveUPI AI)

### Q1. Is the pain real?

- **[Fact]** UPI contributed nearly 86% of total retail payment transactions in FY2025-26 (RBI Annual Report); about 824 million UPI transactions a day were reported for November 2026. [E41, E42]
- **[Fact]** RBI's monthly table for November 2026 lists 763 banks, 24,715.00 million UPI transactions and Rs 31,12,916.56 crore (units as read from the table headers by the checker). [E43]
- **[Reported (press/secondary)]** RBI Ombudsman complaints rose 24.14% to 367,855 in FY25-26, with digital payments, loans, credit reporting and credit cards the biggest sources of grievances (press report). [E44]
- **[Fact]** RBI penalised a co-operative bank (Rs 3 lakh in total, together with a cyber-security lapse) after charges that included failing to compensate certain failed IMPS and UPI transactions not auto-reversed within the prescribed timeline. [E45]
- **[Reported (press/secondary)]** Reported technical-decline rates were high at some banks (Jio Payments Bank 7.23% and Bandhan Bank 2.48% in a March FY25 report). [E46]
- **[Fact]** A UPI dispute case study describes a layered user-facing chain: TPAP, PSP bank, NPCI/UDIR, remitter bank, beneficiary bank and sometimes merchant systems. [E47]
- **[Fact]** Context: 24,02,579 financial fraud complaints were registered on the NCRP in 2025 (all financial fraud, not UPI only). [E48]

Assessment (ours): **moderate to strong at ecosystem level, weak at UPI-dispute level**. Scale and rule-driven failure costs are verified, but no verified source gives the number or cost of UPI disputes at a bank.

### Q2. Who else solves it?

- **[Reported (press/secondary)]** NPCI's own dispute system, URCS, gained auto-acceptance/rejection of chargebacks from 15 February (year taken from the article date, 2025). This is the platform ResolveUPI would plug into, not a competitor. [E49]
- **[Reported (press/secondary)]** NPCI circular OC 240/2026-27 (4 November 2026) adds new reason codes (summary by a regtech vendor; the NPCI PDF was not read). [E12]
- **[Fact]** UPI reason codes are publicly documented, for example 1061 "Credit Not Processed". [E50]
- **[Not established]** No verified source identifies a vendor selling an agentic UPI dispute-investigation product. The research's competitor claims about Mindgate, FSS, M2P and NPST were unsupported or unread and are excluded; the idea's "gap" claim is therefore unverified ("subject to further verification").

### Q3. Who would pay, how much, and from which budget?

- **[Fact]** Costs attached to failed or mishandled disputes: RBI's turnaround circular sets auto-reversal by the beneficiary bank by T+1 and Rs 100 per day if delayed beyond that; the Ombudsman may award up to Rs 3 lakh. [E2, E20]
- **[Assessment (ours)]** Because these obligations sit with banks, banks (and possibly PSPs/TPAPs) are the likely buyers. No verified source confirms who actually purchases dispute tooling.
- **[Reported (press/secondary)]** Press reports state the final compensation terms: losses up to Rs 50,000 are eligible for compensation of up to Rs 25,000 from the bank once during a lifetime. The amounts are not in the RBI release; confirm in the RBI direction text. [E1]
- **[Not established]** No verified price, willingness to pay or budget line exists for a UPI dispute-investigation agent. Any ResolveUPI price would be **our own assumption** and must be labelled as such. The chargeback-vendor prices in Idea 1 are not comparable (different product, merchants rather than banks).

### Q4. Why now?

- **[Fact]** RBI's Amendment Directions on customer liability take effect on 1 January 2027 and introduce a compensation mechanism for small-value fraudulent electronic transactions. [E5, E6]
- **[Reported (press/secondary)]** NPCI circular summaries report a cut in a dispute timeline from 35 to 15 calendar days from 1 August 2026, and new reason codes going live in URCS on 25 November 2026. Both are secondary summaries. [E13, E12]
- **[Fact]** RBI's Governor told bankers to preserve meaningful human oversight wherever an AI error could materially harm a customer; the FREE-AI committee formulated 7 Sutras for AI in finance (a committee report, not binding). [E51, E52]
- **[Fact]** RBI issued guidance on Responsible Adoption of AI (circular RBI/2026-2027/327, 10 December 2026) and on Model Risk Management (3 December 2026). Their contents were not read here (the RAAI PDF is unresolved), so no specific requirement is stated. [E10, E11]
- **[Fact]** RBI's Smart Registry (first phase of the DPIP prototype) has been operational since August 2025. [E53]

## 4. Idea 3: Mule Account Investigation Agent

### Q1. Is the pain real?

- **[Fact]** I4C's Suspect Registry: till 30.06.2026 more than 30.48 lakh suspect identifier records were received from banks and 32.08 lakh Layer 1 mule accounts were shared; earlier readings were 26.48 lakh (31.12.2025, with declined transactions worth Rs 9,055.27 crore) and 27.37 lakh (31.01.2026). [E54, E55, E56]
- **[Fact]** CFCFRMS (I4C) had saved more than Rs 11,158 crore across more than 32.80 lakh complaints till 30.06.2026. [E57]
- **[Fact]** Between 2021 and 2025 more than 65.89 lakh financial-fraud complaints were reported on the NCRP, involving more than 55,050 crore; the NCRP recorded losses of around Rs 19,812.96 crore in 2025 alone. (Totals for 2025 differ between publications: see contradictions.csv and always cite the source and date.) [E58, E59]
- **[Fact]** The Enforcement Directorate had taken up around 257 cybercrime cases under PMLA till 28.02.2026. FIU-India received 4.33 lakh STRs in FY2021-22; a secondary citation of FIU-IND's report counts 434,668 for the year to 31 March 2025. [E60, E61, E62]

Assessment (ours): **strong**. Pain is documented with official (tier 1) government and RBI figures. The figures measure fraud generally; no verified figure counts investigator hours or bank cost per mule case.

### Q2. Who else solves it?

- **[Fact]** RBI's own tool: MuleHunter.ai (built by the RBI Innovation Hub) was described in an RBI report as being tested and deployed in a few large public sector banks, and was reported to replace an earlier rule-based system. At a 9 February 2026 Supreme Court hearing, only 26 out of 53 banks were reported to be employing it. [E63, E64, E65]
- **[Vendor statement]** NICE Actimize's Money Mule Defense says it detects, investigates and prevents mule activity throughout the customer lifecycle; Quantexa reports an 80% reduction in investigation time at scale (vendor-reported); Tookitaki's copilot supports SAR/STR preparation. [E66, E67, E68]
- **[Vendor statement]** Bureau says its Money Mule Score, deployed with a leading Indian bank (unnamed), led to a 60% uplift in mule detection (vendor-reported, one bank). [E69]
- **[Fact]** Market consolidation: Clari5 was acquired by Perfios in February 2025; Lucinity announced in April 2026 that Oracle obtained rights to its case management technology. [E70, E71]
- **[Not established]** No verified source shows that no one offers an investigator-assist agent for Indian bank mule cases; absence cannot be verified from a page.

### Q3. Who would pay, how much, and from which budget?

- **[Price, not an established fact]** Clari5 listing (Capterra India): "Starting Price Rs 4,00,000.00 Per User / one-time". This is a third-party listing price, not a quote or a market fact. [E72]
- **[Price, not an established fact]** Perfios states all pricing is custom-negotiated per enterprise contract by scope, volume and SLA; a reseller page says pricing is on request. [E73, E74]
- **[Fact]** RBI issued Amendment Directions on 'Suspected Money Mule Accounts to Prevent Cyber-enabled Financial Frauds'; they come into effect from 1 July 2027, or an earlier date the bank chooses. [E75, E8]
- **[Assessment (ours)]** Banks subject to these directions are the likely buyers; no verified source confirms who purchases mule-investigation tooling.
- **[Not established]** No verified source gives the budget line (compliance, fraud, or operations) or what an Indian bank would pay for a mule-investigation agent. Vendor efficiency figures (80%, 60%) are vendor claims, not benefits we may promise.

### Q4. Why now?

- **[Fact]** On 4 August 2026 the Supreme Court directed RBI to adopt and circulate a Standard Operating Procedure on mule accounts; RBI issued final KYC Amendment Directions on 27 November 2026, effective 1 July 2027. [E76, E7, E77]
- **[Fact]** RBI launched the Financial Fraud Risk Indicator in May 2025, and the Smart Registry (DPIP prototype) has been operational since August 2025; a press report says concerns were raised about delays in rolling out DPIP. [E78, E53, E79]
- **[Fact]** Adoption is incomplete: only 26 of 53 banks were reported to be using MuleHunter.ai in February 2026. [E65]

## 5. Recommendation for a two-member team

Evidence counts come from the claim-level verification (a claim can serve more than one idea):

"Retained" means the claim passes the rules for use in this report (validated quote in a Verified or Partially Verified source); the sections above use a subset of the retained claims.

| Idea | Claims tagged | Retained (validated quote) | of which official tier 1 | Excluded or unresolved |
|---|---|---|---|---|
| Card Chargeback | 53 | 47 | 20 | 6 |
| UPI Dispute Resolution (ResolveUPI AI) | 57 | 40 | 18 | 17 |
| Mule Account Investigation | 63 | 51 | 18 | 12 |

| Question | Chargeback | UPI dispute (ResolveUPI AI) | Mule investigation |
|---|---|---|---|
| Pain verified | Moderate (card growth, fraud share; no India dispute volumes) | Moderate/strong at ecosystem level; UPI-dispute cost not quantified | **Strong** (official I4C, PIB, RBI figures) |
| Competitors verified | Many mature global vendors with published pricing | None verified for an agentic UPI product (absence unproven); NPCI URCS is the platform | RBI's MuleHunter.ai plus several global vendors; crowded |
| Payer and price verified | Merchant-side vendor prices only | None | Listing/custom pricing only |
| Rule-driven, regulated workflow | Partly (RuPay rules unread) | **Yes** (RBI timelines, compensation, NPCI reason codes) | Yes (final directions from July 2027) |
| Official-source gaps | NPCI/RuPay circulars are scanned PDFs | NPCI circulars 51/52 and others are scanned PDFs | Few; official figures mostly readable |

**Recommendation (our judgement, not a verified fact): build ResolveUPI AI (the UPI Dispute Resolution Agent), with the Mule Account Investigation Agent as the fallback.**

- It has the clearest rule base for an agent to check: RBI turnaround and compensation rules and NPCI reason codes are explicit, which suits a two-person team with synthetic data and a human officer who keeps the final decision.
- It has strong regulatory timing (compensation framework effective 1 Jan 2027, AI-governance guidance in December 2026) and no verified competitor, although the absence of competitors is unproven.
- The mule idea has the strongest verified pain but a crowded field (RBI's own tool plus global vendors) and needs graph/ML detection over transaction data that is hard to fake credibly with synthetic data.
- The chargeback idea has the best pricing evidence, but it is merchant-side, global and mature, and its India-specific rule documents are unread.
- **No idea has verified evidence of who would pay, how much or from which budget.** Treat price and budget as open questions for interviews with banks, and label any figure we use as our assumption.
- **Before relying on this recommendation, read by hand** the scanned NPCI circulars for UPI (ids 51, 52, 26, 17, 54, 9, 18) and the RBI AI guidance (id 11).

## 6. Excluded claims (not relied on anywhere above)

Reasons: the source is Unsupported, Inaccessible or needs manual review, or this claim was not found or not read in an otherwise usable source.

| ID | Idea | Claim (start) | Why excluded |
|---|---|---|---|
| 2 | chargeback | Claude #28: Changes to RuPay chargeback rule and DMS presentment TAT | source Inaccessible |
| 7 | general | Gemini #61: Documents RBI's October 2025 Draft Master Direction strengthening Internal Ombudsman revie | source Inaccessible |
| 8 | mule | Claude #7: Definition of suspected mule transaction (₹1,000 and above, AI/ML monitoring) | source Requires Manual Review |
| 9 | upi | Gemini #43: Establishes UPI Reserve Pay rules including ODR availability, purpose code `77`, ₹10,000/9 | source Requires Manual Review |
| 11 | general | Gemini #46: Official notification text of RBI's RAAI Guidance, 2026 requiring explainability, accounta | source Requires Manual Review |
| 16 | chargeback | Gemini #44: Demonstrates NPCI's rollout of automated chargeback acceptance rules on the AePS ARCS rail | source Requires Manual Review |
| 17 | upi | Gemini #12: Establishes UPI HELP AI-powered support pilot for payment queries, CRN status, and AutoPay | source Requires Manual Review |
| 18 | upi | Gemini #62: Mandates ODR dispute coverage and purpose code `BH` for IoT UPI Circle delegated payments. | source Requires Manual Review |
| 20 | mule,chargeback,general | Gemini #31: Revised Master Directions (July 15, 2024) tightening fraud classification and governance o | source Inaccessible |
| 26 | upi | NotebookLM #19: NPCI Settlement Mandate: Effective Dec 15, 2025 segregation of UPI authorization settlemen | source Requires Manual Review |
| 26 | upi | Gemini #49: Separates UPI Authorization and Dispute settlement cycles and defines `DR - Dispute` NTSL  | source Requires Manual Review |
| 28 | upi | Gemini #41: Amends `NPCI/2022-23/RuPay/019` (dated Oct 4, 2022) and mandates resolving RuPay Credit Ca | source Requires Manual Review |
| 45 | general | Gemini #82: Corroborates RBI Ombudsman grievance classification and digital-payment complaint reportin | source Inaccessible |
| 51 | upi | Gemini #13: Routes non-timeout P2M disputes (`1061`–`1065`, `1096`, `104`, `503`) to Payee PSP Bank wh | source Requires Manual Review |
| 52 | upi | Gemini #50: Standardizes 45-day URCS dispute data retention/TAT while preserving RBI delay compensatio | source Requires Manual Review |
| 54 | upi | Gemini #51: Governs `Check Transaction` status APIs and retry guardrails to prevent API misuse during  | source Requires Manual Review |
| 61 | mule | Gemini #81: Documents PaySim open synthetic mobile-money fraud dataset usage for graph-based AML proto | source Requires Manual Review |
| 64 | upi | Gemini #58: Corroborates Mindgate Solutions' market footprint in Indian UPI switching middleware. | source Requires Manual Review |
| 65 | mule | Gemini #64: Documents statutory duties of Principal Officers under PMLA, 2002 and PMLR, 2005 for STR d | source Requires Manual Review |
| 69 | general | NotebookLM #18: Copyright Rules: Formal copyright filing objection timelines (30 days) and documentation a | source Requires Manual Review |
| 71 | upi | NotebookLM #22: UPI Switch Architecture: System architecture background for Mindgate Vtransact UPI platfor | claim not found in a partially verified source |
| 89 | mule | Gemini #6: Documents Clari5 agentic AML/FRAML features (alert auto-closure, GenAI SAR/STR drafting in | source Inaccessible |
| 91 | mule | NotebookLM #33: Clari5 Deployment Scale: Operating scale processing >10 billion transactions across 500 mi | source Unsupported |
| 93 | mule | Claude #34: Product description (vendor claims unverified) | source Inaccessible |
| 94 | mule | NotebookLM #31: Clari5 Client Footprint: Reference case studies and deployment profiles for Clari5 AML sui | source Unsupported |
| 95 | upi,mule | NotebookLM #13: Core Banking System Gaps: Architecture of legacy CBS engines (Infosys Finacle, Oracle FLEX | source Unsupported |
| 96 | upi | Gemini #60: Corroborates Financial Software & Systems (FSS) switching and reconciliation infrastructur | source Unsupported |
| 103 | upi | NotebookLM #17: Mindgate UPI Software Ownership: Official copyright registrations for `UDIR- Complaint`, ` | source Requires Manual Review |
| 104 | general | Gemini #71: Documents Clari5's enterprise deployment footprint across 60+ financial institutions in 30 | source Requires Manual Review |
| 105 | general | Gemini #74: Corroborates Feedzai's enterprise positioning in financial crime and compliance. | source Requires Manual Review |
| 109 | chargeback | Gemini #38: Documents international pricing benchmarks: DisputeDash flat tiers ($149/$499/$999/mo), Ch | source Requires Manual Review |
| 115 | upi | Claude #44: Government acknowledgement of rise in UPI fraud; attached data not read | source Inaccessible |
| 117 | upi | Gemini #59: Documents M2P Fintech's NPCI-compliant UPI issuer switch and references FSS payment switch | source Unsupported |
| 126 | mule | NotebookLM #26: Mule Account Velocity Case Study: Case study of ₹3.81 Cr deposited into single mule accoun | source Inaccessible |
| 127 | upi | Gemini #39: Documents NPST's role providing UPI switching, reconciliation, and dispute/chargeback work | source Requires Manual Review |
| 138 | mule | Gemini #80: Corroborates IBM synthetic AML dataset architecture (scatter-gather, fan-in/fan-out, cycle | source Inaccessible |
| 140 | mule | Gemini #3: Documents availability of PaySim and IBM AMLSim (`[https://github.com/IBM/AMLSim](https:// | source Inaccessible |
| 143 | chargeback | NotebookLM #3: RuPay Rules & Fee Structure: Mandatory 3DS 2FA liability shift rules, 90–120 day customer  | source Requires Manual Review |
| 155 | chargeback | Claude #33: Acquisition completed | source Inaccessible |

Also excluded from every statement: draft figures (Rs 29,412 / 85%; the 1 Apr 2027 SOP date), the Disputifier "$250 cap", Clari5 scale figures (ids 91, 93, 94, 104), the RuPay 2012 regulations (id 144), and secondary vendor figures that were only marketing (DisputeDash, id 109).

### Unsupported portions of Partially Verified claims (excluded; only the quoted part is relied on)

| ID | Claim | What the automated check recorded about the unsupported or different part |
|---|---|---|
| 1 | Gemini #47 | Volume 24,161.69 crore = claim 24,161.69 crore (match). Value source ₹314 lakh crore (rounded) vs claim ₹314.23 lakh crore (extra decimals not in this document; 314.23 consistent with RBI bulletin 31423250 crore in record 30). Sha |
| 19 | Gemini #5 | Supreme Court order Aug 4, 2026 = match; April 1, 2027 = match ('implement this SOP on or before April 1, 2027'); ₹1000 and above = match; applies to Commercial Banks and Urban Cooperative Banks = match; temporary debit hold, NCRP |
| 25 | Gemini #45 | Claim: OC 001-003 cover evidence uploads + reason-code controls. Index titles: 001 = mandate supporting evidence for dispute resolution; 002 = arbitration/fee settlement/PRD workflow (not evidence); 003 = system controls for charg |
| 27 | NotebookLM #16 | Source 'one month' vs claim '30-day' (wording difference only). Reference RBI/2020-21/21 matches. ODR for failed transactions required by January 1, 2021 (para 3); rule-based and system-driven per Annex 2.1. |
| 32 | NotebookLM #37 | Source: debit card txns fell 408.7 crore (CY2021) to 133.6 crore (CY2025); UPI rose 3,873 crore to 22,828 crore txns. Credit cards rose 216 to 570 crore. No explicit statement of a shift from card PoS to UPI. |
| 37 | Gemini #76 | Sep 11, 2026 matches page date. The Nov 27, 2026 final date is not in this page (it appears in id 34). |
| 39 | Gemini #77 | Word 'supervised' not in this text. |
| 47 | Gemini #30 | (no detail recorded) |
| 59 | NotebookLM #10 | Verifi (Order Insight, RDR) and Ethoca alerts are described. The term 'CDRN' does not appear on this page. The no-free-tools statement is limited to the 9 ranked Chargebacks911 alternatives, not the whole market. |
| 70 | NotebookLM #24 | CFCFRMS: 'more than ₹11,158 crore in more than 32' [lakh complaints] as of 30 June 2026 - matches. SC 4 Aug 2026 SOP on mule accounts - matches, but the word 'binding' is not in the text. BNS Section 111 (organised crime / corpora |
| 74 | Gemini #34 | CDRN and Order Insight are described; network siloing supported. RuPay does not appear anywhere in the text, so the 'lack of RuPay coverage' is not supported. RDR is not itemised for Verifi in the entry. |
| 77 | NotebookLM #34 | Feedzai, Hawk AI, Unit21 are covered; BioCatch, India, BNSS and I4C do not appear anywhere in the text |
| 78 | Gemini #72 | APAC/Philippines/Singapore positioning supported; FRAML and screening for Tookitaki not mentioned in that entry |
| 82 | NotebookLM #8 | Chargebacks911 $1,000+/month: matches. Chargeflow '25% recovery fee' and '$29 per alert': neither figure appears on this page (it only says success-based pricing) |
| 84 | Gemini #33 | merchants, issuers, acquirers: supported; explicit 'hybrid software plus managed services' description not on page |
| 87 | Gemini #36 | enterprise representment positioning supported; 'Order Insight' and 'Consumer Clarity' do not appear; Verifi/Ethoca mentioned only as Chargeflow's own alert providers |
| 92 | NotebookLM #32 | real-time capability supported; no mention of false-positive volumes or limitations (vendor listing is promotional) |
| 98 | NotebookLM #35 | IT Act s.66 covered in detail; BNS only named in a framing sentence; BNSS appears only in the reference list, not discussed |
| 105 | Gemini #74 | (no detail recorded) |
| 112 | NotebookLM #4 | source: Rs 100/day beyond T+5 calendar days, RC 1065, RuPay only, applies when merchant accepts chargeback; claim: Rs 100/day beyond T+5, RC 1065 (figure matches). 'Payable to customer' not stated in text; 'acquirer 2-day credit a |
| 122 | NotebookLM #28 | source: 8,690 crore, 24.65 lakh complaints as of 31 Jan 2026 (matches). Source: 'only 26 out of 53 banks are employing the RBI's mulehunter AI tool' at 9 Feb 2026 SC hearing (claim adds 'commercial'). RBI draft Third Amendment Dir |
| 123 | NotebookLM #23 | (no detail recorded) |
| 125 | NotebookLM #15 | (no detail recorded) |
| 128 | NotebookLM #36 | (no detail recorded) |
| 147 | Gemini #20 | Source: Disputifier 20% of won-back revenue, alerts $17-$27.50; claim: 20% capped at $250, alerts $17-$27.50. The '$250 cap' is not in the text. Chargeflow 25% of recovered chargebacks matches. Refund-and-chargeback collision, Fi9 |
| 148 | Gemini #73 | (no detail recorded) |
| 149 | NotebookLM #6 | Source title: 18 companies. Claim: 18 providers. |
| 151 | Gemini #48 | Source lists 5 parties (TPAP, PSP bank, NPCI/UDIR, remitter bank, beneficiary bank) plus merchant; claim says 6 entities incl. Payer PSP, Payee PSP, CBS and URCS. Not an explicit 6-entity map. |
| 153 | Gemini #57 | Page says Mindgate supplies UPI technology infrastructure/SDK, not 'UPI switch'; UDIR is named separately in section 15. |
| 157 | NotebookLM #5 | Source: INR 3000 filing + INR 3000 review per transaction. Claim: Rs 3,000 + Rs 3,000 per transaction. Match. Billing: source says only the review fee is charged to the member against whom the verdict has been passed; filing-fee p |

## 7. Evidence register (exact URLs and quotes)

Every item is **auto-verified; manual check pending**. "Partially Verified" sources are relied on only for the quoted portion. The m.rbi.org.in addresses in the original workbook redirect to the RBI homepage, so the working www.rbi.org.in address is given.

**E1** · S131 · tier 2 · Verified · auto-verified; manual check pending  
RBI Introduces Revised Customer Protection Framework for Digital Banking Fraud  
URL: https://www.angelone.in/news/economy/rbi-introduces-revised-customer-protection-framework-for-digital-banking-fraud  
Claim tag: Claude #41 (supported) | Location: Compensation Framework section  
Quote: "victims of digital payment fraud involving losses of up to ₹50,000 will be eligible for compensation of up to ₹25,000 from their bank once during their lifetime."  
Caveat: Press report of the final compensation terms; the RBI release (id 35) does not state the amounts.  

**E2** · S13 · tier 1 · Verified · auto-verified; manual check pending  
Harmonisation of TAT and customer compensation for failed transactions (RBI/2019-20/67)  
URL: https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11693  
Claim tag: Claude #2 (supported) | Location: Annex, row 4 (UPI)  
Quote: "auto reversal (R) by the Beneficiary bank latest on T + 1 day. ₹100/- per day if delay is beyond T + 1 day."  
Caveat: Same circular as 12 and 14 (RBI/2019-20/67).  

**E3** · S14 · tier 1 · Verified · auto-verified; manual check pending  
Harmonisation of Turn Around Time (TAT) and customer compensation for failed transactions (`RBI/2019-20/67`)  
URL: https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11693  
Claim tag: Gemini #27 (supported) | Location: Annex, row 4(b) UPI  
Quote: "Account debited but transaction confirmation not received at merchant location (payment to merchant). Auto-reversal within T + 5 days."  
Caveat: RBI/2019-20/67 is from Sept 2019; whether it has been amended since was not checked. Text says "transfer of funds", not "P2P".  

**E4** · S5 · tier 1 · Verified · auto-verified; manual check pending  
Customer Protection – Limiting Liability of Customers in Unauthorised Electronic Banking Transactions (RBI/2017-18/15)  
URL: https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=11040  
Claim tag: Claude #1 (supported) | Location: Para 6(a) and Table 2 (paras 7-8)  
Quote: "Third party breach where the deficiency lies neither with the bank nor with the customer but lies elsewhere in the system,"  

**E5** · S35 · tier 1 · Verified · auto-verified; manual check pending  
Press release: amendment directions on customer liability in digital transactions  
URL: https://rbi.org.in/SCRIPTS/BS_PressReleaseDisplay.aspx?prid=63011  
Claim tag: Claude #4 (supported) | Location: Para 2  
Quote: "the Reserve Bank has today issued the following Amendment Directions, which shall come into effect from January 1, 2027"  

**E6** · S36 · tier 1 · Verified · auto-verified; manual check pending  
Press release: draft amendment directions on customer liability  
URL: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=62340  
Claim tag: Claude #5 (supported) | Location: Para 1  
Quote: "limiting liability of customers in unauthorised electronic banking transactions in 2017. Upon a review, it has been decided to issue revised instructions"  

**E7** · S132 · tier 3 · Verified · auto-verified; manual check pending  
RBI issues final directions on freezing suspected money mule accounts  
URL: https://rmaindia.org/rbi-issues-final-directions-on-freezing-suspected-money-mule-accounts-new-kyc-rules-and-implementation-guide-for-banks/  
Claim tag: Claude #38 (supported) | Location: opening paragraph  
Quote: "issued final KYC Amendment Directions on 27 November 2026"  

**E8** · S29 · tier 1 · Verified · auto-verified; manual check pending  
Payment Banks (Know Your Customer) Amendment Directions, 2026 (`RBI/2026-27/316`)  
URL: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13768&Mode=0  
Claim tag: Gemini #4 (supported) | Location: Para 3(2)  
Quote: "These Directions shall come into effect from July 1, 2027, or on such earlier date, as a bank may decide to implement the SOP."  

**E9** · S142 · tier 2 · Verified · auto-verified; manual check pending  
Reserve Bank of India Authentication Mechanisms Directions 2025  
URL: https://kpmg.com/in/en/insights/2025/12/reserve-bank-of-india-rbi-authentication-mechanisms-for-digital-payment-transactions-directions-2025.html  
Claim tag: Claude #42 (supported) | Location: summary paragraph  
Quote: "1 April 2026 is the effective date of compliance for regulated entities in India. Basis the directions, all digital payment transactions in India are required"  

**E10** · S43 · tier 1 · Verified · auto-verified; manual check pending  
RBI Circulars Index (`RBI/2026-2027/327`)  
URL: https://www.rbi.org.in/scripts/bs_circularindexdisplay.aspx  
Claim tag: Gemini #15 (supported) | Location: Circular index listing  
Quote: "RBI/2026-2027/327 CO.FD.PSD.No.S208/08-13-193/2026-2027 10.12.2026 FinTech Department Guidance on Responsible Adoption of Artificial Intelligence (RAAI Guidance) in the Financial Sector, 2026"  
Caveat: Index/listing page: proves the circular exists, guidance text itself not read.  

**E11** · S46 · tier 1 · Verified · auto-verified; manual check pending  
RBI Press Releases Index (Model Risk Management Guidance, 2026)  
URL: https://www.rbi.org.in/Scripts/BS_PressreleaseDisplay.aspx  
Claim tag: Gemini #78 (supported) | Location: Press releases listing under Dec 03, 2026  
Quote: "RBI issues ‘Guidance on Regulatory Principles for Model Risk Management, 2026’"  
Caveat: Index/listing page: proves the entry exists, text not read.  

**E12** · S152 · tier 3 · Verified · auto-verified; manual check pending  
UPI Dispute Rules: NPCI Adds Codes for Overcharges, Duplicates  
URL: https://bfsi.eletsonline.com/upi-dispute-rules-npci/  
Claim tag: NotebookLM #20 (supported) | Location: opening paragraph  
Quote: "Operating circular NPCI/UPI/OC No. 240/2026-27, dated 4 November 2026, adds new reason codes for overcharges, duplicate payments"  

**E13** · S120 · tier 3 · Verified · auto-verified; manual check pending  
NPCI notifies revised TAT for Fraud and Wrong Credit chargebacks (OC 235/2026-27)  
URL: https://teamleaseregtech.com/updates/article/57921/npci-notified-regarding-the-revised-turnaround-time-tat-for-responding/  
Claim tag: Claude #16 (supported) | Location: summary bullet 1  
Quote: "from 35 calendar days to 15 calendar days, effective August 1, 2026."  
Caveat: TeamLease RegTech summary of NPCI OC 235/2026-27, not the circular.  

**E14** · S33 · tier 1 · Verified · auto-verified; manual check pending  
Payment Systems Report, June 2025  
URL: https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23436  
Claim tag: NotebookLM #1 (supported) | Location: Para 2.32  
Quote: "As of June 2025, there were 111.64 crore outstanding cards in India, including 11.12 crore credit cards and 100.52 crore debit cards."  

**E15** · S55 · tier 1 · Verified · auto-verified; manual check pending  
Table 58: Payment System Indicators  
URL: https://www.rbi.org.in/SCRIPTS/PublicationsView.aspx?id=23883  
Claim tag: Gemini #23 (supported) | Location: Table 58 (Concld.), row 4.1  
Quote: "4.1 Credit Cards 47741 2109197 60238 2362471"  
Caveat: Growth percentages are computed from table volumes, not printed in the table.  

**E16** · S30 · tier 1 · Verified · auto-verified; manual check pending  
Payment System Indicators (RBI Bulletin)  
URL: https://www.rbi.org.in/scripts/bs_viewbulletin.aspx/BS_ViewBulletin.aspx?Id=24569  
Claim tag: Gemini #22 (supported) | Location: Table 45 Payment System Indicators, Part I, row 4.1 (volume in lakh, value in ₹ crore)  
Quote: "4.1 Credit Cards (4.1.1 to 4.1.2) 60237.64 4935.77 6052.67 6324.47 2362471 191170 208186 202449"  

**E17** · S42 · tier 1 · Verified · auto-verified; manual check pending  
RBI Annual Report 2025–26 (Fraud Trends Summary)  
URL: https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1466  
Claim tag: Gemini #25 (supported) | Location: Fraud trends section  
Quote: "While number of frauds was highest under card/internet/digital payments category during 2023-24 and 2024-25, advances category accounted for the largest share in 2025-26"  

**E18** · S49 · tier 1 · Verified · auto-verified; manual check pending  
Report on Trend and Progress of Banking in India  
URL: https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23639  
Claim tag: Gemini #24 (supported) | Location: Footnote 12 / fraud section  
Quote: "Based on the date of occurrence of frauds, during 2024-25, the share of card / internet frauds in the total stood at 66.8 per cent in terms of number of cases."  

**E19** · S4 · tier 1 · Verified · auto-verified; manual check pending  
Annual Report of Ombudsman Scheme, 2024–25  
URL: https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23441  
Claim tag: Gemini #26 (supported) | Location: Chapter 1, para 1.13  
Quote: "(i) loans and advances, (ii) credit cards, (iii) mobile / electronic banking, (iv) deposit accounts, and (v) ATM / Debit cards"  

**E20** · S10 · tier 1 · Verified · auto-verified; manual check pending  
FAQs on Reserve Bank - Integrated Ombudsman Scheme (RB-IOS), 2026  
URL: https://www.rbi.org.in/commonman/english/scripts/FAQs.aspx?Id=3407  
Claim tag: Gemini #29 (supported) | Location: FAQ 23  
Quote: "the RBI Ombudsman may provide compensation up to Rs 3 lakh for loss of the complainant’s time, expenses incurred, harassment / mental anguish suffered, etc."  

**E21** · S157 · tier 2 · Partially Verified · auto-verified; manual check pending  
What is the Arbitration Fees for BCS RuPay?  
URL: https://www.npcisupport.org.in/portal/en/kb/articles/what-is-the-arbitration-fees-for-bcs-rupay-12-9-2022  
Claim tag: NotebookLM #5 (partial) | Location: KB article body  
Quote: "Kindly note the Arbitration filing and review fees are INR 3000.00 each per transaction irrespective of the disputed transaction amount."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E22** · S112 · tier 3 · Partially Verified · auto-verified; manual check pending  
IMPORTANT: NPCI Circular on RuPay Card Chargeback Compensation  
URL: https://www.technodg.com/news/important-npci-circular-on-rupay-card-chargeback-compensation.html  
Claim tag: NotebookLM #4 (partial) | Location: News & Announcement body, paragraph 2  
Quote: "will attract a penalty fee of Rs 100.00 per day beyond T+5 calendar days (where T is the transaction date) in case Merchant/Clients is accepting the Chargeback."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E23** · S57 · tier 3 · Verified · auto-verified; manual check pending  
7 best chargeback management software for 2026  
URL: https://www.guideflow.com/blog/chargeback-management-software  
Claim tag: NotebookLM #7 (supported) | Location: Section 1. Chargebacks911  
Quote: "handling prevention, evidence preparation, and representment as a managed service rather than a self-serve tool"  

**E24** · S75 · tier 3 · Verified · auto-verified; manual check pending  
Best Ecommerce Chargeback Prevention Tools  
URL: https://chargebackhit.com/blog/best-ecommerce-chargeback-prevention-tools/  
Claim tag: Gemini #32 (supported) | Location: Section 5. Chargebacks911  
Quote: "Chargebacks911 states that its Intelligent Source Detection process identifies the true source of chargebacks."  

**E25** · S84 · tier 3 · Partially Verified · auto-verified; manual check pending  
Chargebacks911 Official Website  
URL: https://chargebacks911.com/  
Claim tag: Gemini #33 (partial) | Location: Institutions section  
Quote: "Chargebacks911 provides unparalleled services to both acquirers and issuers."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E26** · S87 · tier 3 · Partially Verified · auto-verified; manual check pending  
Chargeflow vs. Justt Comparison  
URL: https://www.chargeflow.io/chargeflow-vs-justt  
Claim tag: Gemini #36 (partial) | Location: top section  
Quote: "Justt is an AI-driven chargeback representment platform aimed at enterprise merchants."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E27** · S73 · tier 3 · Verified · auto-verified; manual check pending  
Best Chargeback Management Software  
URL: https://dashdevs.com/blog/best-chargeback-management-software/  
Claim tag: Gemini #37 (supported) | Location: Section 2. Justt  
Quote: "Enterprise merchants with large datasets, multiple processors, and significant monthly dispute volume who want fully automated representment"  

**E28** · S85 · tier 3 · Verified · auto-verified; manual check pending  
Chargeflow Official Website  
URL: https://www.chargeflow.io/  
Claim tag: Gemini #35 (supported) | Location: features section; integrations section says 'Choose from 100+ native integrations' with Shopify and Stripe  
Quote: "1,000+ Data Points Chargeflow automatically collects and enriches thousands of data points from multiple sources."  

**E29** · S74 · tier 3 · Partially Verified · auto-verified; manual check pending  
Best Chargeback Software: 10 Prevention Platforms for 2026  
URL: https://cside.com/blog/best-chargeback-prevention-software  
Claim tag: Gemini #34 (partial) | Location: Verifi entry  
Quote: "You need both Verifi and Ethoca if you take both cards, because they do not share data."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E30** · S116 · tier 2 · Verified · auto-verified; manual check pending  
Mastercard's Ethoca teams with ChargebackZero  
URL: https://www.indiainfoline.com/news/business/mastercards-ethoca-teams-with-chargebackzero-to-lower-chargebacks  
Claim tag: Claude #27 (supported) | Location: paragraph 2  
Quote: "Businesses receive notifications through the ChargebackZero dashboard that combines multiple forms of alerts from various card issuers"  

**E31** · S149 · tier 3 · Partially Verified · auto-verified; manual check pending  
Top Chargeback Management Platforms Providers \| Compare 18 Companies  
URL: https://marketplace.afponline.org/category/chargeback-management/chargeback-management-platforms  
Claim tag: NotebookLM #6 (partial) | Location: Page title  
Quote: "Top Chargeback Management Platforms Providers | Compare 18 Companies"  
Caveat: Partially verified source: rely only on the quoted portion.  

**E32** · S83 · tier 3 · Verified · auto-verified; manual check pending  
Chargebacks911 Alternatives: 4 Options Compared  
URL: https://www.chargeback.io/blog/best-chargebacks911-alternatives  
Claim tag: NotebookLM #11 (supported) | Location: summary near top  
Quote: "Chargebacks911 settled an FTC and Florida enforcement action in November 2023. The settlement bars it from merchants combining affiliate sales and recurring supplement billing."  

**E33** · S76 · tier 3 · Verified · auto-verified; manual check pending  
Best Justt Alternatives (chargeback management pricing comparison)  
URL: https://www.chargeback.io/ru/blog/best-justt-alternatives  
Claim tag: Claude #25 (supported) | Location: key points near top  
Quote: "Expect no published Justt rate, only a pay-when-we-win performance model. Chargeflow bills 25% per recovered chargeback and $29 per deflected alert."  

**E34** · S86 · tier 3 · Verified · auto-verified; manual check pending  
Chargeflow vs. Chargebacks911 Comparison  
URL: https://www.chargeflow.io/blog/chargeflow-vs-chargebacks911-which-chargeback-solution-for-your-business  
Claim tag: Gemini #42 (supported) | Location: pricing section; table row 'Chargeflow 25% of recovered chargebacks / Chargebacks911 Custom quote'  
Quote: "Chargeflow publishes a standard recovery rate. With Chargebacks911, ask for the rate, recurring fees and exit terms in writing."  

**E35** · S82 · tier 3 · Partially Verified · auto-verified; manual check pending  
Chargebacks911 Alternative  
URL: https://www.chargeflow.io/chargeflow-vs-chargebacks911  
Claim tag: NotebookLM #8 (partial) | Location: intro  
Quote: "Chargebacks911 combines dispute alerts with semi-automated representment, and typically requires a 2-year minimum contract starting at $1,000+ per month."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E36** · S147 · tier 3 · Partially Verified · auto-verified; manual check pending  
The 5 Best Chargeback & Dispute Management Software Tools in 2026  
URL: https://aissist.io/insights/best-chargeback-management-software  
Claim tag: Gemini #20 (partial) | Location: Disputifier section  
Quote: "Key facts: 20% of won-back revenue; alerts $17–$27.50 each; Shopify rating 4.6 from 137 reviews."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E37** · S58 · tier 3 · Verified · auto-verified; manual check pending  
7 Best Chargeback Management Software Tools (2026)  
URL: https://beastinsights.com/best/chargeback-management-software  
Claim tag: NotebookLM #9 (supported) | Location: #4 Justt entry  
Quote: "Pricing Pay-on-win: a share of recovered revenue. The rate is quoted per merchant and not public"  

**E38** · S108 · tier 3 · Verified · auto-verified; manual check pending  
How do I fight a chargeback (Stripe India fee cited)  
URL: https://echai.ventures/startingup/getting-paid/how-do-i-fight-a-chargeback-and-how-do-i-stop-getting-them  
Claim tag: Claude #43 (supported) | Location: 'Where it differs' > Cards issued abroad  
Quote: "Stripe India charges Rs 1,000 for each dispute you receive, whatever the outcome."  

**E39** · S74 · tier 3 · Partially Verified · auto-verified; manual check pending  
Best Chargeback Software: 10 Prevention Platforms for 2026  
URL: https://cside.com/blog/best-chargeback-prevention-software  
Claim tag: NotebookLM #12 (supported) | Location: Intro 'Why it matters' and cside entry  
Quote: "VAMP hits merchants at a 0.9% dispute-plus-enumeration ratio in 2026"  
Caveat: Partially verified source: rely only on the quoted portion.  

**E40** · S53 · tier 1 · Verified · auto-verified; manual check pending  
RuPay Consolidated Circular V1.0  
URL: https://www.npci.org.in/uploads/Ru_Pay_Consolidated_Circular_V1_0_b9a1bd52b3.pdf  
Claim tag: Gemini #21 (supported) | Location: Clause 26.4  
Quote: "Members shall refer to and be guided by the RuPay PG on RuPay dispute management rules and"  

**E41** · S41 · tier 1 · Verified · auto-verified; manual check pending  
RBI Annual Report 2025–26 (Chapter IX)  
URL: https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1469  
Claim tag: Gemini #18 (supported) | Location: Para IX.7  
Quote: "UPI continued to account for the largest share in retail payments, contributing nearly 86 per cent of total retail payment transactions during the year."  

**E42** · S154 · tier 2 · Verified · auto-verified; manual check pending  
UPI volume grows 21% in November, value rises 18% to Rs 31.13 trillion  
URL: https://www.business-standard.com/finance/news/upi-volume-grows-21-in-november-value-rises-18-to-rs-31-13-trillion-126120100279_1.html  
Claim tag: Gemini #53 (supported) | Location: para 4  
Quote: "UPI averaged around 824 million transactions a day in November"  

**E43** · S56 · tier 1 · Verified · auto-verified; manual check pending  
UPI Product Statistics (April–November 2026)  
URL: https://www.npci.org.in/product/upi/product-statistics  
Claim tag: Gemini #52 (supported) | Location: Monthly table, FY 2026-27  
Quote: "November-2026 763 24,715.00 31,12,916.56"  

**E44** · S101 · tier 2 · Verified · auto-verified; manual check pending  
Digital Payment Failures and Loan Closure Woes Drive RBI Ombudsman Complaints to 3.68 Lakh  
URL: https://www.moneylife.in/article/digital-payment-failures-and-loan-closure-woes-drive-rbi-ombudsman-complaints-to-368-lakh/82351.html  
Claim tag: Claude #8 (supported) | Location: Opening paragraph  
Quote: "rose 24.14% to 367,855 in FY25-26, with digital payments, loans, credit reporting and credit cards emerging as the biggest sources of customer grievances"  

**E45** · S44 · tier 1 · Verified · auto-verified; manual check pending  
RBI Monetary Penalty Press Release (`2025-2026/732`)  
URL: https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=60848  
Claim tag: Gemini #56 (supported) | Location: Charges sustained  
Quote: "provide compensation for certain failed IMPS and UPI transactions, which were not auto-reversed within the prescribed timeline."  

**E46** · S145 · tier 2 · Verified · auto-verified; manual check pending  
SBI's UPI transaction failure rate highest among peers in FY25  
URL: https://www.livemint.com/news/sbis-upi-transaction-failure-rate-highest-among-peers-in-fy25-axis-bank-has-the-lowest-says-report-11744966462179.html  
Claim tag: Gemini #55 (supported) | Location: para 5  
Quote: "Jio Payments Bank (7.23 per cent) and Bandhan Bank (2.48 per cent) were the major banks that reported high TD rates."  

**E47** · S151 · tier 3 · Partially Verified · auto-verified; manual check pending  
UPI Dispute Resolution Case Study  
URL: https://github.com/sudiptaSD/UPI-DISPUTE-RESOLUTION-CASE-STUDY  
Claim tag: Gemini #48 (partial) | Location: case study section on UDIR  
Quote: "The user-facing chain is layered: TPAP, PSP bank, NPCI/UDIR, remitter bank, beneficiary bank, and sometimes merchant systems."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E48** · S97 · tier 2 · Verified · auto-verified; manual check pending  
Cyber fraud losses in 2025 and CFCFRMS savings (MHA reply)  
URL: https://www.dynamitenews.com/national/cyber-frauds-mount-to-rs22495-crore-in-2025-over-rs8000-crore-saved-through-rapid-response-system  
Claim tag: Claude #11 (supported) | Location: Sharp Rise in Complaints and Financial Losses  
Quote: "24,02,579 financial fraud complaints were registered on the NCRP in 2025"  

**E49** · S118 · tier 2 · Verified · auto-verified; manual check pending  
New UPI rule on automatic acceptance/rejection of chargebacks from Feb 15  
URL: https://business-standard.com/finance/personal-finance/new-upi-rule-on-automatic-acceptance-rejection-of-chargebacks-from-feb-15-125021200820_1.html  
Claim tag: Claude #14 (supported) | Location: Key highlights of the new mechanism  
Quote: "The auto acceptance/rejection functionality will be implemented in the UPI Dispute Resolution System (URCS) from February 15."  

**E50** · S81 · tier 3 · Verified · auto-verified; manual check pending  
Chargeback Reason Codes & Evidence Documents  
URL: https://razorpay.com/docs/payments/disputes/submit-evidence  
Claim tag: Claude #24 (supported) | Location: UPI tab (also a separate Rupay tab with codes 1061, 1062, 1064 etc. and Suggested Documents)  
Quote: "1061 - Credit Not Processed Reason Description : The business failed to process the credit after the customer cancelled or returned the goods or services."  

**E51** · S3 · tier 1 · Verified · auto-verified; manual check pending  
Address by Governor Sanjay Malhotra at FIBAC 2026  
URL: https://www.rbi.org.in/scripts/BS_SpeechesView.aspx?id=1567  
Claim tag: Gemini #17 (supported) | Location: Speech body, list of recommendations  
Quote: "Preserve meaningful human oversight at every point where an AI system's error could cause material harm to a customer or to financial stability."  

**E52** · S48 · tier 1 · Verified · auto-verified; manual check pending  
Report of the Committee to Develop a Framework for Responsible and Ethical Enablement of Artificial Intelligence (FREE-AI)  
URL: https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1306  
Claim tag: Gemini #16 (supported) | Location: Para 4.3.1  
Quote: "the Committee has formulated 7 Sutras - a set of foundational principles that will guide the development, deployment, and governance of AI in the financial sector."  

**E53** · S41 · tier 1 · Verified · auto-verified; manual check pending  
RBI Annual Report 2025–26 (Chapter IX)  
URL: https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1469  
Claim tag: Claude #22 (supported) | Location: Para IX.11  
Quote: "The first phase of the DPIP prototype - namely, the establishment of the Smart Registry - has been operational since August 2025."  

**E54** · S24 · tier 1 · Verified · auto-verified; manual check pending  
National Cybercrime Response Mechanism (`PRID=2287674`)  
URL: https://www.pib.gov.in/PressReleaseDetail.aspx?PRID=2287674&reg=3&lang=1  
Claim tag: Gemini #1 (supported) | Location: Suspect Registry bullet  
Quote: "Till 30.06.2026, more than 30.48 lakh suspect identifier data received from Banks and 32.08 lakh Layer 1 mule accounts have been shared"  

**E55** · S15 · tier 1 · Verified · auto-verified; manual check pending  
I4C Rajya Sabha Reply on Suspect Registry (`PRID=2223095`)  
URL: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2223095  
Claim tag: Gemini #65 (supported) | Location: Rajya Sabha reply text  
Quote: "26.48 lakh Layer 1 mule accounts have been shared with the participating entities of Suspect Registry and declined transactions worth Rs. 9055.27 crores."  

**E56** · S6 · tier 1 · Verified · auto-verified; manual check pending  
Cybercrime Proceeds Linked to Money Laundering Networks (`PRID=2244499`)  
URL: https://www.pib.gov.in/PressReleaseDetail.aspx?PRID=2244499&reg=6&lang=1  
Claim tag: Gemini #2 (registry part) (supported) | Location: Suspect Registry paragraph  
Quote: "Till 31.01.2026, more than 23.05 lakh suspect identifier data received from Banks and 27.37 lakh Layer 1 mule accounts have been shared"  

**E57** · S23 · tier 1 · Verified · auto-verified; manual check pending  
MHA/I4C Press Release on CFCFRMS & Account Freeze Grievance Portal (`PRID=2290366`)  
URL: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2290366&reg=3&lang=1  
Claim tag: Gemini #63 (supported) | Location: CFCFRMS paragraph  
Quote: "As per CFCFRMS operated by I4C, till 30.06.2026, financial amount of more than Rs. 11,158 Crore has been saved in more than 32.80 lakh complaints."  

**E58** · S156 · tier 2 · Verified · auto-verified; manual check pending  
Volume 6 Issue 10 of 2026  
URL: https://ijlr.iledu.in/wp-content/uploads/2026/12/V6I10101F.pdf  
Claim tag: NotebookLM #25 (supported) | Location: discussion of CFCFRMS/NCRP SOP  
Quote: "between 2021 and 2025, more than 65.89 lakh financial-fraud complaints were reported on the NCRP, involving more than 55,050 crore"  

**E59** · S146 · tier 2 · Verified · auto-verified; manual check pending  
Six-year cybercrime losses (I4C data)  
URL: https://www.newsbytesapp.com/news/science/this-is-how-much-india-lost-to-cybercrimes-in-6-years/story  
Claim tag: Claude #12 (supported) | Location: Crime surge section  
Quote: "In 2025 alone, the National Cyber Crime Reporting Portal recorded losses of around ₹19,812.96 crore"  

**E60** · S6 · tier 1 · Verified · auto-verified; manual check pending  
Cybercrime Proceeds Linked to Money Laundering Networks (`PRID=2244499`)  
URL: https://www.pib.gov.in/PressReleaseDetail.aspx?PRID=2244499&reg=6&lang=1  
Claim tag: Gemini #2 (supported) | Location: para 1  
Quote: "till 28.02.2026, the Directorate has taken up around 257 cases related to cybercrime for investigation under the provisions of Prevention of Money Laundering Act, 2002 (PMLA)"  

**E61** · S107 · tier 1 · Verified · auto-verified; manual check pending  
FIU-IND Annual Report 2021–22  
URL: https://fiuindia.gov.in/pdfs/downloads/AnnualReport2021_22.pdf  
Claim tag: Gemini #69 (supported) | Location: Executive summary / opening  
Quote: "During FY 2021-22, FIU-India received 4.33 Lakh (0.4 million) Suspicious Transaction Reports (STRs)"  

**E62** · S67 · tier 3 · Verified · auto-verified; manual check pending  
AML in India Whitepaper  
URL: https://complead.ai/resources/whitepapers/aml-in-india  
Claim tag: Gemini #68 (supported) | Location: AML in India page, FIU-IND section  
Quote: "FIU-IND's annual report for the year to 31 March 2025 counts 434,668 suspicious transaction reports"  

**E63** · S40 · tier 1 · Verified · auto-verified; manual check pending  
RBI Annual Report 2024–25 (Chapter VI)  
URL: https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1436  
Claim tag: Gemini #11 (supported) | Location: Para VI.54; agenda VI.55  
Quote: "This solution is currently being tested and deployed in a few large public sector banks."  

**E64** · S133 · tier 2 · Verified · auto-verified; manual check pending  
RBI Launched MuleHunter.ai to Curb Financial Frauds  
URL: https://india.entrepreneur.com/business-news/rbi-launched-mulehunterai-to-curb-financial-digital-frauds/483939  
Claim tag: Claude #19 (supported) | Location: para 4  
Quote: "It replaces the earlier rule-based system, which was failed to deliver accurate and timely results."  

**E65** · S122 · tier 2 · Partially Verified · auto-verified; manual check pending  
PDF - White Black Legal Law Journal (Digital Arrest Fraud)  
URL: https://www.whiteblacklegal.co.in/public/uploads/issues/1796471368_B4LlhA_ANURAG_CHAUDHARI_3.pdf  
Claim tag: NotebookLM #28 (part) (supported) | Location: Supreme Court timeline, 9 February 2026 entry  
Quote: "currently only 26 out of 53 banks are employing the RBI's"  
Caveat: Partially verified source: rely only on the quoted portion.  

**E66** · S119 · tier 3 · Verified · auto-verified; manual check pending  
NiCE Actimize Launches Real-Time Money Mule Defense Solution  
URL: https://www.nice.com/press-releases/nice-actimize-launches-realtime-money-mule-defense-solution-to-detect-illicit-activity  
Claim tag: Claude #32 (supported) | Location: press release first paragraph  
Quote: "Money Mule Defense Solution designed to detect, investigate and prevent mule account activity occurring throughout the entire customer lifecycle"  

**E67** · S114 · tier 3 · Verified · auto-verified; manual check pending  
Lending Fraud & Decision Intelligence  
URL: https://www.quantexa.com/solutions/lending-fraud/  
Claim tag: Gemini #10 (supported) | Location: THE IMPACT section  
Quote: "80% reduction in investigation time (at scale)"  

**E68** · S68 · tier 3 · Verified · auto-verified; manual check pending  
AML System Software (FinCense & FinMate)  
URL: https://www.tookitaki.com/compliance-hub/aml-system-software  
Claim tag: Gemini #7 (supported) | Location: Agentic AI Copilot section  
Quote: "It supports SAR/STR preparation"  

**E69** · S79 · tier 3 · Verified · auto-verified; manual check pending  
Bureau introduces Money Mule Score  
URL: https://theprint.in/ani-press-releases/bureau-introduces-money-mule-score-to-tackle-rising-identity-theft-in-the-bfsi-segment/2045167/  
Claim tag: Claude #36 (supported) | Location: Article body, paragraph after CEO quote  
Quote: "Bureau’s partnership with a leading Indian bank for the deployment of Money Mule Score led to a 60% uplift in money mule detection"  

**E70** · S90 · tier 2 · Verified · auto-verified; manual check pending  
Clari5 company profile (CB Insights)  
URL: https://www.cbinsights.com/company/customer-xps  
Claim tag: Claude #35 (supported) | Location: About Clari5  
Quote: "In February 2025, Clari5 was acquired by Perfios."  

**E71** · S66 · tier 3 · Verified · auto-verified; manual check pending  
AML Case Management Software Guide  
URL: https://www.roe-ai.com/guides/aml-case-management-software  
Claim tag: Gemini #8 (supported) | Location: Comparison table, Lucinity row  
Quote: "Lucinity announced in April 2026 that Oracle obtained rights to its case management technology"  

**E72** · S88 · tier 3 · Verified · auto-verified; manual check pending  
Clari AML Price, Features, Reviews & Ratings  
URL: https://www.capterra.in/software/212865/clari-aml  
Claim tag: NotebookLM #30 (supported) | Location: Capterra India product page, pricing box  
Quote: "Starting Price ₹4,00,000.00 Per User / one-time"  

**E73** · S124 · tier 3 · Verified · auto-verified; manual check pending  
Perfios meaning: why Indian loan apps send it, priced on quote  
URL: https://productgrowth.in/tools/banking-api/perfios/  
Claim tag: NotebookLM #14 (supported) | Location: Pricing - Enterprise Custom  
Quote: "All pricing is custom-negotiated per enterprise contract based on scope, volume, and SLA requirements."  

**E74** · S125 · tier 3 · Partially Verified · auto-verified; manual check pending  
Perfios Pricing & Reviews 2026  
URL: https://www.techjockey.com/detail/perfios  
Claim tag: NotebookLM #15 (partial) | Location: Perfios Pricing section  
Quote: "Perfios pricing is available on request at techjockey.com."  
Caveat: Partially verified source: rely only on the quoted portion.  

**E75** · S34 · tier 1 · Verified · auto-verified; manual check pending  
Press Release: Amendment Directions on 'Suspected Money Mule Accounts' (`PRID=64062`)  
URL: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64062  
Claim tag: Gemini #75 (supported) | Location: Headline; list of six Amendment Directions  
Quote: "RBI Issues Amendment Directions on ‘Suspected Money Mule Accounts to Prevent Cyber-enabled Financial Frauds’"  

**E76** · S37 · tier 1 · Partially Verified · auto-verified; manual check pending  
Press Release: Draft Amendment Directions on Suspected Money Mule Accounts (`PRID=63587`)  
URL: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63587  
Claim tag: Claude #6 (supported) | Location: Para 1; para 4  
Quote: "The Hon'ble Supreme Court in its order dated August 4, 2026 has directed the Reserve Bank to adopt and circulate a Standard Operating Procedure (SOP)"  
Caveat: Partially verified source: rely only on the quoted portion.  

**E77** · S137 · tier 2 · Verified · auto-verified; manual check pending  
RBI tightens rules to stop money mule accounts from July 2027  
URL: https://news24online.com/business/rbi-tightens-rules-to-stop-money-mule-accounts-from-july-2027-customers-get-7-days-to-explain-suspicious-transactions/957625/amp  
Claim tag: Claude #37 (supported) | Location: para 3  
Quote: "The amended Know Your Customer (KYC) directions were issued on November 27 and will come into effect from July 1, 2027."  

**E78** · S129 · tier 2 · Verified · auto-verified; manual check pending  
RBI Advises Banks to Integrate DoT's Financial Fraud Risk Indicator  
URL: https://www.scconline.com/blog/post/2025/07/03/dot-welcomes-rbi-adivsory-on-financial-fraud-risk-indicator/  
Claim tag: Claude #21 (supported) | Location: What is Financial Fraud Risk Indicator section  
Quote: "launched Financial Fraud Risk Indicator in May 2025."  

**E79** · S106 · tier 2 · Verified · auto-verified; manual check pending  
FinMin urges RBI to push rollout of digital fraud detection platform  
URL: https://www.business-standard.com/finance/news/fin-min-pushes-rbi-to-expedite-launch-of-platform-to-curb-digital-frauds-125093000979_1.html  
Claim tag: Claude #23 (supported) | Location: first paragraph  
Quote: "has raised concerns with the Reserve Bank of India (RBI) over delays in rolling out the Digital Payments Intelligence Platform (DPIP)"  

---
Generated by script from `verification_results.csv` and `claims_detail.csv`; no file in this folder was modified.

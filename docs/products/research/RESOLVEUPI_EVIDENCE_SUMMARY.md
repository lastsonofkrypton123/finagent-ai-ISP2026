# ResolveUPI AI: verified evidence summary (for slides)

> **Copy for the team repository (11 December 2026).** Copied from `C:\dev\source-verification\`; the originals there are unchanged. Only the verification-status disclosure and the "not committed" notes were edited. **Manual verification has started but is not complete.** As of the last check of the saved `Manual_Verification_Checklist.xlsx` (file saved 11 Dec 2026 15:58), no individual source was recorded as manually confirmed (all 157 rows read "Not started"). Until the team records a result per source in that workbook, every source below is **automated-verified only** and none may be described as manually confirmed.

Prepared from the source verification in `C:\dev\source-verification\`. Every statement below was checked against the text of the cited document; the source id (S#) points to `verification_results.csv` for the exact quote. "Verified" means the source says it, not that it is still current.

**Bottom line:** the regulatory backbone for ResolveUPI AI (RBI timelines, liability, compensation, Ombudsman, 2FA) is well supported by RBI primary sources. The NPCI dispute-rule details are supported only through secondary summaries because the NPCI circulars are scanned PDFs. The competitor-gap claim is not verified.

## 1. The rules ResolveUPI AI must work within (RBI)

- Failed UPI transfers must be auto-reversed by T+1; UPI merchant payments by T+5; the bank pays Rs 100 per day for each day of delay beyond that, and the credit is made without waiting for a customer complaint.  `[S13 (T1), S14 (T1)]`
  - Caveat: RBI/2019-20/67 dates from Sept 2019. Whether it has been amended since was NOT checked. The circular says "transfer of funds", not "P2P".
- Customer liability for unauthorised electronic transactions is tiered: zero liability if reported within 3 working days; limited liability (Rs 5,000 / 10,000 / 25,000 by account type) if reported in 4-7 working days; beyond that per the bank's Board policy.  `[S5 (T1)]`
  - Caveat: 2017 framework. A 2026 amendment exists (next point).
- RBI issued Amendment Directions on customer liability on 24 Jun 2026, effective 1 Jan 2027, introducing a compensation mechanism for small-value fraudulent electronic transactions. The draft was published 6 Mar 2026.  `[S35 (T1), S36 (T1)]`
  - Caveat: The RBI release does not state the compensation amounts.
- Press reports give the final terms as: losses up to Rs 50,000 are eligible for compensation of up to Rs 25,000, once per lifetime. An earlier draft reported Rs 29,412 / 85%; do not use the draft figures.  `[S131 (T2), S136 (T2)]`
  - Caveat: Amounts come from a press report only (secondary). Confirm in the RBI direction text before putting numbers on a slide.
- The RBI Ombudsman (RB-IOS 2026) can award up to Rs 3 lakh compensation for the complainant's time, expenses and harassment.  `[S10 (T1)]`
  - Caveat: A separate Rs 30 lakh cap for consequential loss is mentioned in the same FAQ.
- RBI requires an online dispute resolution (ODR) system that is rule-based and system-driven for failed transactions (RBI/2020-21/21).  `[S27 (T1)]`
  - Caveat: Only partly verified: the source says "one month" where the research said "30-day".
- RBI enforces the timelines: a monetary penalty (Rs 3 lakh in total) was imposed on a co-operative bank, with the notice citing failure to compensate failed IMPS/UPI transactions that were not auto-reversed in time.  `[S44 (T1)]`
  - Caveat: One enforcement example (urban co-operative bank). The same notice also cited a cyber-security lapse, so the Rs 3 lakh is not solely for late compensation.
- All digital payment transactions must be authenticated by at least two distinct factors; compliance date 1 April 2026.  `[S50 (T1), S142 (T2)]`

## 2. How NPCI disputes work now (what the agent must model)

- NPCI introduced auto-acceptance/rejection of chargebacks in the UPI dispute system (URCS) from 15 Feb 2025.  `[S118 (T2)]`
  - Caveat: News report; the year is inferred from the article date. NPCI's own circular (id 16) is a scanned PDF and was not read.
- NPCI circular OC 240/2026-27 (4 Nov 2026) added new reason codes and went live in URCS on 25 Nov 2026; code 1084 was discontinued and "Wrong Credit Chargeback" was renamed "Wrong Payment - Reversal Request". A further circular changes P2M routing from 23 Dec 2026.  `[S152 (T3), S121 (T3)]`
  - Caveat: Verified against secondary summaries (TeamLease RegTech etc.), not the NPCI PDFs.
- The timeline for beneficiary banks on Fraud and Wrong Credit chargebacks was reported cut from 35 to 15 calendar days from 1 Aug 2026.  `[S120 (T3)]`
  - Caveat: Secondary summary only. The NPCI circulars that would confirm the dispute turnaround time (ids 52, 51) are scanned PDFs: read them yourself before using this number.
- UPI and RuPay dispute reason codes and their required evidence are documented (for example 1061 Credit Not Processed; partial acceptance for two categories).  `[S81 (T3), S102 (T3)]`
  - Caveat: Vendor/blog sources (tier 3) quoting NPCI rules.
- A UPI dispute passes through several parties (TPAP, PSP bank, NPCI/UDIR, remitter bank, beneficiary bank, merchant) and customers lack status visibility.  `[S151 (T3)]`
  - Caveat: Case study (tier 3). The research said a six-entity map; the source lists five parties plus the merchant.

## 3. Scale and the problem (context slides)

- UPI processed about 24,162 crore transactions worth about Rs 314 lakh crore in FY2025-26 (RBI table: 24,161.69 crore volume; Rs 31,423,250 crore value).  `[S31 (T1), S1 (T1)]`
  - Caveat: PIB rounds the value to Rs 314 lakh crore; the RBI table gives the exact figure.
- UPI accounted for nearly 86% of total retail payment transactions in FY2025-26 (RBI Annual Report).  `[S41 (T1)]`
  - Caveat: RBI says "total retail payment transactions", not "retail digital".
- UPI averaged around 824 million transactions a day in November 2026.  `[S154 (T2)]`
  - Caveat: News report.
- Fraud context: 24,02,579 financial fraud complaints were registered on the NCRP in 2025 with Rs 22,495 crore reported in 2025; CFCFRMS had saved more than Rs 11,158 crore across more than 32.80 lakh complaints as of 30 Jun 2026.  `[S97 (T2), S23 (T1)]`
  - Caveat: Different measures and dates (reported vs saved): always quote the as-of date and the measure.
- Technical declines vary a lot by bank (March FY25: Jio Payments Bank 7.23%, Bandhan Bank 2.48%).  `[S145 (T2)]`
  - Caveat: News report of NPCI data.

## 4. Evidence for "a human officer keeps the final decision" and safe AI use

- RBI's Governor (FIBAC, 11 Aug 2026) stressed explainability, red-teaming and meaningful human oversight where AI errors could harm customers.  `[S3 (T1)]`
- The RBI FREE-AI committee report sets out 7 Sutras and 26 recommendations on responsible AI in finance.  `[S48 (T1)]`
  - Caveat: A committee report that recommends; it is not binding regulation.
- Final SOP on mule accounts (27 Nov 2026, effective 1 Jul 2027) says banks must avoid automatically freezing entire accounts, which supports escalating uncertain cases to a human.  `[S137 (T2), S29 (T1)]`
  - Caveat: Earlier draft said 1 Apr 2027; use the final date.

## 5. Do NOT put on a slide

- Any claim that **no competitor** offers an agentic UPI dispute product. Absence cannot be verified from a page; the research itself says "subject to further verification". Competitor-adjacent claims about Mindgate, FSS, M2P and others were unsupported or unread (ids 71, 96, 117 and Scribd ids 64, 143).
- Clari5 scale figures (10 billion transactions, 500 million accounts, 15 countries): the source does not say this and Clari5's own pages disagree (ids 91, 93, 94, 104).
- The NPCI turnaround-time numbers as settled facts (35 to 15 days, 45-day URCS retention): confirm in the NPCI circulars (ids 51, 52, scanned PDFs) first.
- The RBI "Guidance on Responsible Adoption of AI" (id 11) as a source of specific requirements: the PDF was not read.
- Draft figures (Rs 29,412 / 85%; 1 Apr 2027 SOP date) as final.

## 6. Source list for the statements above

Tier 1 = RBI/NPCI/PIB/government; 2 = research or reputable news; 3 = vendor/blog/other. Use the `www.rbi.org.in` address (the `m.rbi.org.in` links in the workbook redirect to the RBI homepage).

| ID | Tier | Status | Source | Working URL |
|---|---|---|---|---|
| S1 | 1 | Partially Verified | A Decade of Transforming India's Digital Payment Landscape (`PRID=2257 | https://www.pib.gov.in/PressReleasePage.aspx?PRID=2257087 |
| S3 | 1 | Verified | Address by Governor Sanjay Malhotra at FIBAC 2026 | https://www.rbi.org.in/scripts/BS_SpeechesView.aspx?id=1567 |
| S5 | 1 | Verified | Customer Protection – Limiting Liability of Customers in Unauthorised  | https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=11040 |
| S10 | 1 | Verified | FAQs on Reserve Bank - Integrated Ombudsman Scheme (RB-IOS), 2026 | https://www.rbi.org.in/commonman/english/scripts/FAQs.aspx?Id=3407 |
| S13 | 1 | Verified | Harmonisation of TAT and customer compensation for failed transactions | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11693 |
| S14 | 1 | Verified | Harmonisation of Turn Around Time (TAT) and customer compensation for  | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11693 |
| S23 | 1 | Verified | MHA/I4C Press Release on CFCFRMS & Account Freeze Grievance Portal (`P | https://www.pib.gov.in/PressReleasePage.aspx?PRID=2290366&reg=3&lang=1 |
| S27 | 1 | Partially Verified | Online Dispute Resolution (ODR) System for Digital Payments | https://www.rbi.org.in/commonman/english/scripts/Notification.aspx?Id=3194 |
| S29 | 1 | Verified | Payment Banks (Know Your Customer) Amendment Directions, 2026 (`RBI/20 | https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13768&Mode=0 |
| S31 | 1 | Verified | Payment System Indicators, June 2026 | https://rbi.org.in/scripts/PSIUserView.aspx?Id=61 |
| S35 | 1 | Verified | Press release: amendment directions on customer liability in digital t | https://rbi.org.in/SCRIPTS/BS_PressReleaseDisplay.aspx?prid=63011 |
| S36 | 1 | Verified | Press release: draft amendment directions on customer liability | https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=62340 |
| S41 | 1 | Verified | RBI Annual Report 2025–26 (Chapter IX) | https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1469 |
| S44 | 1 | Verified | RBI Monetary Penalty Press Release (`2025-2026/732`) | https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=60848 |
| S48 | 1 | Verified | Report of the Committee to Develop a Framework for Responsible and Eth | https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1306 |
| S50 | 1 | Verified | Reserve Bank of India (Authentication mechanisms for digital payment t | https://rbi.org.in/SCRIPTS/BS_ViewMasDirections.aspx?id=12898 |
| S81 | 3 | Verified | Chargeback Reason Codes & Evidence Documents | https://razorpay.com/docs/payments/disputes/submit-evidence |
| S97 | 2 | Verified | Cyber fraud losses in 2025 and CFCFRMS savings (MHA reply) | https://www.dynamitenews.com/national/cyber-frauds-mount-to-rs22495-crore-in-2025-over-rs8000-crore-saved-through-rapid-response-system |
| S102 | 3 | Verified | Dispute Management (UPI merchant stack) | https://docs.juspay.io/upi-merchant-stack/docs/resources/dispute-management |
| S118 | 2 | Verified | New UPI rule on automatic acceptance/rejection of chargebacks from Feb | https://business-standard.com/finance/personal-finance/new-upi-rule-on-automatic-acceptance-rejection-of-chargebacks-from-feb-15-125021200820_1.html |
| S120 | 3 | Verified | NPCI notifies revised TAT for Fraud and Wrong Credit chargebacks (OC 2 | https://teamleaseregtech.com/updates/article/57921/npci-notified-regarding-the-revised-turnaround-time-tat-for-responding/ |
| S121 | 3 | Verified | NPCI standardisation of UPI dispute management rules in URCS (OC 240/2 | https://teamleaseregtech.com/updates/article/61096/npci-standardisation-of-upi-dispute-management-rules-in-urcs/ |
| S131 | 2 | Verified | RBI Introduces Revised Customer Protection Framework for Digital Banki | https://www.angelone.in/news/economy/rbi-introduces-revised-customer-protection-framework-for-digital-banking-fraud |
| S136 | 2 | Verified | RBI sets Rs 50,000 cap on small-value digital fraud claims | https://www.businesstoday.in/personal-finance/banking/story/rbi-sets-rs-50000-cap-on-small-value-digital-fraud-claims-how-will-that-affect-you-519585-2026-03-07 |
| S137 | 2 | Verified | RBI tightens rules to stop money mule accounts from July 2027 | https://news24online.com/business/rbi-tightens-rules-to-stop-money-mule-accounts-from-july-2027-customers-get-7-days-to-explain-suspicious-transactions/957625/amp |
| S142 | 2 | Verified | Reserve Bank of India Authentication Mechanisms Directions 2025 | https://kpmg.com/in/en/insights/2025/12/reserve-bank-of-india-rbi-authentication-mechanisms-for-digital-payment-transactions-directions-2025.html |
| S145 | 2 | Verified | SBI's UPI transaction failure rate highest among peers in FY25 | https://www.livemint.com/news/sbis-upi-transaction-failure-rate-highest-among-peers-in-fy25-axis-bank-has-the-lowest-says-report-11744966462179.html |
| S151 | 3 | Partially Verified | UPI Dispute Resolution Case Study | https://github.com/sudiptaSD/UPI-DISPUTE-RESOLUTION-CASE-STUDY |
| S152 | 3 | Verified | UPI Dispute Rules: NPCI Adds Codes for Overcharges, Duplicates | https://bfsi.eletsonline.com/upi-dispute-rules-npci/ |
| S154 | 2 | Verified | UPI volume grows 21% in November, value rises 18% to Rs 31.13 trillion | https://www.business-standard.com/finance/news/upi-volume-grows-21-in-november-value-rises-18-to-rs-31-13-trillion-126120100279_1.html |

Remaining official-source gaps relevant to ResolveUPI (read by hand before the final presentation): NPCI circulars 51, 52, 26, 17, 54, 9, 18, 28 and 16 (scanned PDFs), and RBI RAAI Guidance (11).

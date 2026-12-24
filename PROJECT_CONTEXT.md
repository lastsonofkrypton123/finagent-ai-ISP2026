# PROJECT_CONTEXT.md: ResolveUPI AI full project history

Last updated: 19 December 2026 (sections 9, 11 and 14 refreshed; other sections are as of 12 December). Labels used: **Completed**, **Pending**, **Provisional**, **Unverified**, **Assumption**. If something is not written here, it is not known; do not guess.

## 1. Course and objective
- Course: *Reimagining Finance with Agentic AI*, Ahmedabad University, ISP December 2026, taught by Prof. Arun Gupta. Pass / Not Pass; 100% attendance.
- Course repository (instructor, read-only for us): https://github.com/ArunGupta1987/isp-2026-student, cloned at `C:\dev\isp-2026-student`. It has Session 01 and Session 02 folders (slides as `.pptx`), `Course Outline.md`, and a README with the daily submission procedure. No Session 02 "Afternoon Guide" file was present when last checked (11 Dec 2026).
- Each team builds a finance agentic-AI product in its own public GitHub repo. Daily: `LOG.md` entry, a one-page reflection written together without AI, a session tag and repo link, submitted on Google Classroom before 9:30 AM next class day. Final: live prototype at the ISP Expo.
- Rule: no real customer data, passwords or API keys; repos are public.

## 2. Team
| Member | GitHub | Repo access (checked 11 Dec 2026) |
|---|---|---|
| Rudra Mehta | `lastsonofkrypton123` (owner) | admin |
| Aryan Patel | `aryanp8-gif` | write; invitation accepted, none pending |
| Ahmad (no surname given) | `ahmadm1506` | write; invitation accepted, none pending |

Proposed responsibilities (**Provisional** until all three confirm; agreed 14 Dec 2026, see ADR 0001 and README): Rudra: overall architecture, agent development and orchestration, rule engine, final integration and GitHub management. Aryan: synthetic dataset, ground-truth labels, three mock banking systems, lookup and retrieval tools. Ahmad: human approval interface, Communication Agent and drafting, evaluation framework and dashboard. Testing, debugging, documentation, source verification and presentation are shared. Each member must understand the whole project.
History: the team changed early (Session 1); the previous team's repository was left and its local copy removed. The earlier plan assumed a two-member team; the final team is three.

## 3. Timeline
- **Session 01, 10 Dec 2026:** repo created; tools installed; three idea cards (`docs/products/ideas.md`); competitor research done in Claude.ai and recorded; ResolveUPI AI provisionally selected; README overview written from a Word doc (`C:\dev\ResolveUPI AI.docx`); Session 1 log; tag `session-01`.
- **Session 02, 11 Dec 2026:** deep-research source verification; problem brief; final verified research report; evidence summary; manual verification checklist; three-member team finalised; project confirmed final.
- **12 Dec 2026:** this memory and handover system created.

## 4. The three agent ideas (from `ideas.md`, Session 01; historical, do not edit)
1. **Chargeback Intelligence Agent:** analyst at an Indian card-issuing bank or merchant's bank; reads dispute evidence, finds the reason code, checks required evidence, requests missing items.
2. **UPI Dispute Resolution Agent (ResolveUPI AI):** dispute desk analyst at an Indian bank handling UPI complaints.
3. **Mule Account Investigation Agent:** fraud monitoring analyst; traces linked accounts, compares patterns, ranks alerts with explanations.

## 5. Deep Research and consolidation
- Research was run with **Claude, Gemini and NotebookLM**. Their citations were consolidated by the team into `C:\Users\RUDRA\Downloads\ISP_Session02_Source_Verification.xlsx` (original, untouched; SHA-256 `ac79096feb68bf4499e4ee2e93039f09e6f108f51b5c620dd4979aed33387cdf`): 157 URL groups (163 raw entries), each with claims tagged like "Gemini #47". 61 were marked "Official first".
- Session 01 competitor research (Claude.ai) is in `docs/products/ideas.md` and is marked unverified there.

## 6. Source verification methodology (hallucination detection)
All work in `C:\dev\source-verification\` (outside the repo; nothing there is committed).
1. Parsed a copy of the workbook with Python `zipfile` (no installs).
2. Fetched every URL; recorded status, redirects, content; extracted text (PDFs via `pdftotext`; no OCR).
3. Subagents compared each claim with the saved text and had to give a **verbatim quote**. A script rejected any quote not found in the saved text, and could only **downgrade** a status, never upgrade.
4. Statuses: Verified, Partially Verified, Unsupported, Requires Manual Review, Inaccessible. Source tiers: 1 (RBI/NPCI/PIB/FIU/government), 2 (docs/products/research/reputable news), 3 (vendor/blog/other).
5. Duplicate detection, contradiction cross-checks, and a spot-check of 9 random Verified claims (none wrong; weakness: multi-part claims carry one quote).
- **Known pitfalls found:** `m.rbi.org.in` links all redirect to the RBI homepage (use `www.rbi.org.in`); a soft-404 on an NPCI page; scanned image-only NPCI/FIU PDFs (IDs 9, 16, 17, 18, 26, 28, 51, 52, 54, 65) that no tool could read; RBI PDF downloads blocked; PIB pages needing a browser.
- "Verified" means *the source says it*, not that the rule is still current, and not that the claim is true in practice.

**Results (automated, 157 sources):** Verified 90; Partially Verified 30; Unsupported 5 (IDs 91, 94, 95, 96, 117); Requires Manual Review 21; Inaccessible 11. Claim level: 0 contradicted, 11 not found; 131 valid quotes, 0 rejected.

**Contradictions recorded** (`contradictions.csv`): draft compensation figures (Rs 29,412 / 85%) vs final (loss up to Rs 50,000, compensation up to Rs 25,000, once per lifetime; amounts only from a press report); mule SOP date draft 1 Apr 2027 vs final 1 Jul 2027; Clari5 figures differing across its pages; differing fraud statistics by date and measure; turnaround rules from different regimes.

## 7. Comparison and recommendation
`docs/products/research/FINAL_VERIFIED_RESEARCH.md` answers the four faculty questions for all three ideas (Is the pain real? Who else solves it? Who would pay, how much, from which budget? Why now?). Summary of judgement (ours, not verified fact):
- **ResolveUPI AI:** clearest rule base (RBI timelines and compensation, NPCI reason codes), feasible with synthetic data for a small team, human-in-the-loop fits, strong timing (RBI liability and compensation amendments effective 1 Jan 2027). Weakness: no verified UPI-dispute volumes or costs; NPCI circulars unread.
- **Mule Account Investigation:** strongest verified pain (official I4C, PIB, RBI figures) but crowded (RBI Innovation Hub's MuleHunter.ai plus global vendors) and needs graph/ML detection that is hard to fake with synthetic data. Fallback option.
- **Chargeback Intelligence:** best pricing evidence, but merchant-side, global and mature; India/RuPay rule documents unread. Weakest for India.
- **No idea has verified evidence of who pays, how much, or from which budget.**

## 8. Why ResolveUPI AI was selected (**final**, confirmed by the user 11 Dec 2026)
Rule-driven and auditable workflow, feasible prototype on synthetic data, human officer retains control, regulatory timing, and the team's earlier choice in Session 01. Competitor absence is **unverified**.

## 9. Key decisions
- Finance area: Payments and Disputes. Synthetic data only. Human approval for every financial decision.
- Development decisions (14 Dec 2026): architecture, stack, AI model, dataset, metrics, rules and mock systems are in `docs/decisions/0001` to `0007`; the plan is `docs/planning/IMPLEMENTATION_PLAN.md`.
- Agent assists only; it does not reverse transactions, move money or message customers.
- Architecture (19 Dec 2026): ADR 0009, adopted by Rudra following the TA's guidance (reported, not written down) and **pending confirmation by Aryan and Ahmad**: three AI agents (Intake, Decision, Communication); Evidence is a deterministic Python module. It partly supersedes ADR 0001's four agents. Build status: `SESSION_HANDOVER.md`.
- Business hypotheses (**unvalidated, our assumptions**; revised 24 Dec 2026): Pilot Rs 10,000/month (1,000 investigations), Professional Rs 30,000/month (5,000), Enterprise Rs 75,000+/month (custom volume); Rs 5 per additional investigation on Pilot and Professional. These replace the earlier pilot Rs 3 to 6 lakh and annual licence Rs 18 to 45 lakh. No target institution has been interviewed.
- Regulatory currency rules: see `docs/products/PROBLEM_BRIEF.md` section 2. In short: RBI/2019-20/67 (T+1/T+5, Rs 100 per day) is a 2019 circular, amendment **not checked**; 2017 liability framework being replaced from 1 Jan 2027; mule-account KYC directions final 27 Nov 2026 effective 1 Jul 2027 (earlier 1 Apr 2027 draft is superseded); NPCI circular details are secondary summaries only; RBI AI guidance (Dec 2026) is guidance, contents unread; RuPay 2012 regulations excluded.

## 10. Verification progress
- **Automated verification: completed.** TA approval of this approach: **not confirmed**.
- **Manual verification: started, incomplete.** `C:\dev\source-verification\Manual_Verification_Checklist.xlsx` (sheets Progress / Quick Checks 90 / Targeted Checks 30 / Detailed Review 37; assigned Rudra 79, teammate 78). When last read from disk (saved 11 Dec 2026 15:58) all 157 rows said "Not started"; progress made in an open Excel session may be unsaved. **Re-read the workbook before stating any count.** 10 scanned PDFs are flagged for visual inspection; 5 PDFs were not machine-read.
- Priority manual reads: NPCI circulars (IDs 51, 52, 26, 17, 54, 9, 18, 28, 16) and the RBI AI guidance (ID 11); confirm currency of RBI/2019-20/67.

## 11. Files and locations
| Path | What |
|---|---|
| `C:\dev\finagent-ai-ISP2026` | Team repo (this folder). GitHub: `lastsonofkrypton123/finagent-ai-ISP2026`; the old `finagent-ai` URL redirects to it |
| `C:\dev\source-verification\` | Verification work: `FINAL_VERIFIED_RESEARCH.md`, `RESOLVEUPI_EVIDENCE_SUMMARY.md`, `VERIFICATION_REPORT.md`, `SHORTLIST.md`, `verification_results.csv`, `claims_detail.csv`, `contradictions.csv`, `duplicates.csv`, `Manual_Verification_Checklist.xlsx`, `sources.json`, `cache/`, `cache_text/`, `live_text/`, `original_copy.xlsx` |
| `docs/products/research/` (in repo) | Copies of the final research report and evidence summary (with corrected disclosure). The "two-member" wording in the report's recommendation section is left as originally written. |
| `C:\dev\isp-2026-student` | Instructor course repo (read-only for us) |
| `C:\dev\finagent-ai` | Older local folder name used in notes before 19 Dec 2026; the repository was renamed to `finagent-ai-ISP2026` |
| `C:\dev\ResolveUPI AI.docx` | Original project overview Word document |
| `C:\Users\RUDRA\Downloads\ISP_Session02_Source_Verification.xlsx` | Original research workbook |

## 12. Git history (`finagent-ai-ISP2026`, formerly `finagent-ai`; branch `main`; list as of 12 Dec 2026)
`3b5c8c7` initial README; `3fb168c` Session 1 idea cards; `505abd6` Step 6 competitor research and provisional selection; `692b220` ResolveUPI README overview; `46dc407` Session 1 log (**tag `session-01`**); `0253ba4` to-do list; `74182f5` bold README labels; `eee2fe3` Session 02 problem brief, research and log; `48a747f` finalize three-member team. The memory/handover commit follows. No `session-02` tag exists yet.

## 13. Status of course deliverables (as stated by the user, 12 Dec 2026)
Group Formation Google Sheet: completed. PowerPoint presentation: completed. GitHub Student Developer Pack: deferred. 400-word independent reflection: **pending**. (The course README describes a one-page team reflection written without AI; confirm which format Session 02 requires.)

## 14. Known limitations, assumptions, unresolved issues
- No verified data on UPI dispute volume, handling time, cost per case, buyer, budget or price. Pricing is hypothesis only.
- Competitor gap unverified. Session 01 competitor claims in `docs/products/ideas.md` were never personally checked by the team.
- Many official NPCI documents unread (scanned PDFs); NPCI timelines and reason codes rest on secondary summaries.
- Currency of every cited regulation unchecked, except where stated.
- Automated verification checks that a quote exists in the saved page, not that the quote is complete or current. TA has not confirmed it as acceptable.
- Manual verification incomplete; workbook state must be re-read.
- Role split is provisional; Ahmad's surname not recorded.
- Code now exists (Intake and Communication agents, lookups, rule engine, baseline, evaluation; see `SESSION_HANDOVER.md`); `.gitignore` exists and `.env` stays local. Written 12 Dec 2026: "no code, no `.gitignore`".
- Excel workbook was generated as raw XML and never opened in real Excel by the assistant.

## 14. What is built and deployed (22 Dec 2026)
Summary only; details in `docs/architecture/CURRENT_ARCHITECTURE.md`, open work in `docs/planning/REMAINING_TASKS.md`, the repository audit in `docs/planning/REPOSITORY_AUDIT_2026-12-22.md`.
- **Merged to `main` (PR 76, `a977d66`) and deployed to production on Vercel:** the three-agent pipeline (Intake, Decision, Communication; Evidence and the rule engine are code), one unified Decision Agent whose answers code validates, the complaint inbox, an officer decision panel, a Supabase PostgreSQL database (migrations applied, row-level security, restricted backend login) that stores each investigation, officer decision and audit entry, Supabase email and Google sign-in, and an active-officer role gate. 293 tests pass.
- **Verified:** tests; production `/api/health` and unauthorised-access responses; database row counts (14 saved runs, 3 approved and 2 rejected decisions, all synthetic). **Owner-reported, not re-verified:** a manual production workflow test and the presentation.
- **Not verified or not done:** roles other than admin on the real project; a live-model measurement since the integration; DEV-037; the Vercel 60 s limit; the held-out run (not run; a label-leakage event on 20 Dec is recorded in `LOG.md`); manual verification of regulatory sources (incomplete; no rule confirmed current); MCP tools (`mcp-readonly-tools` branch, not integrated); baseline with a real Anthropic key; native-speaker review; deliverables (deck, reflection, tags).
- **Unchanged honesty rules:** data are synthetic; prices are unvalidated hypotheses; the competitor gap is unverified; TA approval of the automated verification is not confirmed; a human officer decides and nothing is sent, reversed or paid.

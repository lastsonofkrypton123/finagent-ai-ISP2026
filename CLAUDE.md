# CLAUDE.md: ResolveUPI AI (permanent project instructions)

## Read first, every new conversation
Before doing anything, read these three files in this folder, in order:
1. `PROJECT_CONTEXT.md` (full history, decisions, evidence, limitations)
2. `SESSION_HANDOVER.md` (current status, pending tasks, next steps)
3. `LOG.md` (session-by-session record)

## End of every working session (permanent rule)
Before ending any session, update **`SESSION_HANDOVER.md`** (status, completed, pending, decisions, next steps) and add or update that day's entry in **`LOG.md`**. Describe only what was actually done. Then commit and push, but only when the user asks.

## Project
- **Course:** Reimagining Finance with Agentic AI, Ahmedabad University (ISP, December 2026). Instructor: Prof. Arun Gupta. Assessment is Pass / Not Pass; attendance 100%.
- **Final project:** **ResolveUPI AI**, a UPI Dispute Resolution Agent. It helps bank operations staff investigate failed, pending or wrongly debited UPI transactions: gather evidence, find the root cause, check cited rules, recommend an action, draft a customer reply, escalate uncertain cases. A human bank officer makes every final decision. The agent never reverses transactions, moves money or sends customer messages on its own.
- **Data:** synthetic data only. No real customer or bank data.
- **Team (three members):** Rudra Mehta (`lastsonofkrypton123`), Aryan Patel (`aryanp8-gif`), Ahmad (`ahmadm1506`). Aryan and Ahmad have write access to the repository.
- **Repository:** https://github.com/lastsonofkrypton123/finagent-ai-ISP2026 (public; the old `finagent-ai` URL redirects here), branch `main`, local folder `C:\dev\finagent-ai-ISP2026`.

## Repository structure
Root: `README.md`, `PROJECT_CONTEXT.md`, `SESSION_HANDOVER.md`, `LOG.md`. `src/resolveupi/` (code; `agents/` for Intake and Communication), `tests/`, `evaluation/`, `rules/`, `data/` (mock systems and cases), `eval_truth/` (labels), `tools/`, `website/`. `docs/`: `decisions/` (ADRs 0001 to 0009), `architecture/CONTEXT.md` (glossary), `planning/` (IMPLEMENTATION_PLAN, TODO), `design/` (wireframes), `engineering/`, `products/` (PROBLEM_BRIEF, ideas, research). Tag `session-01` marks the Session 01 submission.

## Architecture (ADR 0009, adopted by Rudra 19 Dec 2026; pending Aryan and Ahmad)
Three AI agents: **Intake, Decision, Communication**. **Evidence is a deterministic Python module** (`evidence.py`, not built yet), not an AI agent. The rule engine and orchestrator are plain code. A single-agent baseline is the comparison and fallback. Current build status is in `SESSION_HANDOVER.md`.

## Honesty rules (most important)
- **Never present unverified claims as fact.** Distinguish: verified (automated), manually verified, reported/secondary, vendor claim, our assumption, unverified.
- **Manual verification has started but is not complete.** Do not mark any source as manually confirmed without checking the saved `C:\dev\source-verification\Manual_Verification_Checklist.xlsx` first.
- **Automated verification is not confirmed by the TA.** Do not claim TA approval.
- **Do not call a regulation current** without confirming its currency. Never present drafts or superseded rules as requirements.
- **Prices are unvalidated hypotheses (revised 24 Dec 2026, shown on the website's Pricing page):** Pilot Rs 10,000/month (1,000 investigations), Professional Rs 30,000/month (5,000), Enterprise Rs 75,000+/month (custom); Rs 5 per additional investigation on Pilot and Professional. They replace the earlier pilot Rs 3 to 6 lakh and annual licence Rs 18 to 45 lakh, which older documents still quote. No verified evidence supports any price, buyer or budget.
- The competitor gap is **unverified**; absence of a competitor cannot be proved from web pages.
- Do not do new Deep Research unless the user asks.

## Workflow and guidelines
- Plan before building; read each change before accepting it. Never weaken a test to make it pass.
- Small, clear commits. **Do not commit or push unless the user asks.** Show `git diff` first when asked to.
- Never rewrite history, move or delete the `session-01` tag, or edit Session 01 records (`ideas.md`, the Session 1 part of `LOG.md`).
- The repo is **public**: never store passwords, API keys, tokens or real customer data. Keys belong only in `.env`; `.gitignore` exists and ignores `.env`.
- Prefer Python standard library; install nothing without asking. Windows: use forward slashes in Git Bash; commit trailer `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Keep this file short. Put detail in `PROJECT_CONTEXT.md`.

## Faculty requirements (from the course repository `C:\dev\isp-2026-student`, read-only; do not modify)
- Each afternoon: fill in the day's `LOG.md` entry; a one-page team reflection written **together, without AI** (PDF); commit and push, create the session tag (for example `session-02`) and give the repository link at that tag; submit on Google Classroom **before 9:30 AM** on the next class day. Both teammates submit.
- Use public information, mock data and realistic synthetic data by default. No real customer or confidential bank data.
- Final deliverable: a working prototype of an agentic AI application, shown live at the ISP Expo.

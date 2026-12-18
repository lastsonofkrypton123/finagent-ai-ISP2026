# ResolveUPI AI

**An Agentic AI Solution for UPI Dispute Resolution**

**Course:** Reimagining Finance with Agentic AI

**Institution:** Ahmedabad University

## Team Members

Final three-member team:

- **Rudra Mehta** ([lastsonofkrypton123](https://github.com/lastsonofkrypton123))
- **Aryan Patel** ([aryanp8-gif](https://github.com/aryanp8-gif))
- **Ahmad** ([ahmadm1506](https://github.com/ahmadm1506))

## Problem Statement

When UPI transactions fail, remain pending or result in incorrect debits, bank operations teams may need to investigate records across multiple banking systems. Manual investigation can be time-consuming, inconsistent and prone to errors.

## Our Proposed Solution

ResolveUPI AI is an AI-powered investigation agent designed to assist Indian banks in resolving UPI payment disputes.

The agent will:

- Analyse core banking records, UPI switch logs and simulated NPCI transaction status.
- Identify the root cause of payment disputes.
- Provide evidence-backed explanations.
- Check applicable, verified RBI and NPCI rules.
- Recommend corrective actions.
- Draft customer-friendly responses.
- Escalate uncertain cases for human review.

A human bank officer will retain final decision-making authority. The agent will not independently reverse transactions or transfer money.

## What Makes Our Product Different?

Our proposed solution combines multi-source investigation, root-cause analysis, regulatory rule checking and customer response drafting within a single workflow.

Our initial competitor research suggests a potential gap in this combined workflow. **This gap is unverified:** the Session 02 source verification found no evidence of a competing agentic UPI dispute product, but absence cannot be proved from web pages, so it remains subject to further verification.

## Data and Implementation

The prototype will use synthetic transaction records, simulated banking logs and fictional customer complaints. No real customer or confidential banking data will be used.

## Proposed Team Responsibilities

*Provisional until all three members confirm. Everyone learns the whole project; testing, debugging, documentation, source verification and presentation are shared.*

- **Rudra Mehta:** Overall system architecture, agent development and orchestration, deterministic rule engine, final integration and GitHub repository management.
- **Aryan Patel:** Synthetic dataset creation, ground-truth labels, three mock banking systems, and transaction lookup and data retrieval tools.
- **Ahmad:** Human approval interface, Communication Agent and customer response drafting, evaluation framework and results dashboard.

## Current Status

**Session 02 (11 December 2026):** ResolveUPI AI, the UPI Dispute Resolution Agent, is our **final selected project** for the three-member team.

- Problem brief: [docs/products/PROBLEM_BRIEF.md](docs/products/PROBLEM_BRIEF.md) (the four faculty questions, customers, solution, feasibility, human oversight)
- Research: [docs/products/research/FINAL_VERIFIED_RESEARCH.md](docs/products/research/FINAL_VERIFIED_RESEARCH.md) and [docs/products/research/RESOLVEUPI_EVIDENCE_SUMMARY.md](docs/products/research/RESOLVEUPI_EVIDENCE_SUMMARY.md)
- Progress log: [LOG.md](LOG.md)
- Expo website (static, 3D diagram, sandbox on sample data, proof page): [site/](site/README.md)
- Design decisions: [docs/decisions/](docs/decisions/) (ADRs 0001 to 0007) and the development plan: [docs/planning/IMPLEMENTATION_PLAN.md](docs/planning/IMPLEMENTATION_PLAN.md)
- Development status (14 December 2026): design complete, no code yet. Open blockers are listed in docs/planning/IMPLEMENTATION_PLAN.md section 8.

**Verification status:** sources were checked by an automated process. Manual verification has started but is **not complete**; no individual source is recorded as manually confirmed yet.

**Regulations:** rules cited in the research carry their dates, and none is presented as a current requirement unless confirmed. RBI's liability and compensation amendments take effect on 1 January 2027; NPCI circular details are secondary summaries until the scanned circulars are read.

**Pricing:** the pilot (Rs 3 to 6 lakh) and annual licence (Rs 18 to 45 lakh) ranges in the problem brief are **unvalidated business hypotheses**.

**Still open:** manual verification and interviews with target institutions.

---

# finagent-ai

Team project for the ISP course **Reimagining Finance with Agentic AI** (December 2026).

## About

This repository holds our team's work on applying agentic AI to finance.

## Team

- [lastsonofkrypton123](https://github.com/lastsonofkrypton123) (Rudra Mehta)
- [aryanp8-gif](https://github.com/aryanp8-gif) (Aryan Patel)
- [ahmadm1506](https://github.com/ahmadm1506) (Ahmad)

## Getting started

```bash
git clone https://github.com/lastsonofkrypton123/finagent-ai.git
cd finagent-ai
```

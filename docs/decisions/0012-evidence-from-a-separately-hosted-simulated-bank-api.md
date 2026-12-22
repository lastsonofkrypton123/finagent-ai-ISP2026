# ADR 0012: Evidence comes from a separately hosted, simulated bank API

Date: 22 December 2026. Status: accepted by Rudra Mehta (Option A); not confirmed by the other team members.
(Number 0011 is used by the open role-policy pull request.)

## Context
TA feedback (reported by the owner): the workflow must make real external, non-LLM API calls during an investigation.

## Decision
`evidence.py` reads the three records over HTTPS from a read-only service (`bank_api/`) deployed as its own project,
holding a snapshot of the development records only. It changes ADR 0007 for the deployed app: the JSON files remain
for tests, evaluation and an explicit local mode. Unavailable is kept apart from missing and gets no recommendation.

## Alternatives not taken
Reading Supabase `mock_bank` (needs a new login on the live project, which has no backup); a Supabase Edge Function
(TypeScript, against ADR 0002); a free host that sleeps (would time out).

## Consequences
A second deployment and a shared key to manage. It is our own simulation, not a third-party or bank API.

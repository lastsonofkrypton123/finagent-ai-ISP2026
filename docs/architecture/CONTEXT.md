# ResolveUPI AI

An assistant that helps bank operations staff investigate failed, pending or wrongly debited UPI transactions and recommend an action. A human bank officer makes every final decision.

## Language

**Complaint**:
The raw text a customer wrote about a problem, in English, Hindi or Hinglish.
_Avoid_: Ticket, query, request

**Claim**:
What the customer says happened, as extracted from the Complaint. Unverified; it records the customer's words, not the facts.
_Avoid_: Finding, fact, allegation

**Evidence**:
What the bank's records show about the transaction, found by looking them up. Separate from, and may disagree with, the Claim. Gathered by a deterministic Python module, not an AI agent (ADR 0009, adopted by Rudra, pending teammate confirmation).
_Avoid_: Proof, data

**Case**:
The record carried through the agents for one Complaint, holding its Claim, Evidence, recommendation and audit trail.
_Avoid_: Dispute (see below), ticket

**Dispute category**:
The type of problem: failed, pending or wrongly debited. Used only as a label on a Claim or a Case, never as a word for the Case itself. A Complaint outside these three is **out of scope**.
_Avoid_: Dispute (as a noun for the Case)

**Root cause**:
Why the transaction ended up in its state, as established from Evidence. Never stated by the Intake Agent.
_Avoid_: Reason, issue

**Recommendation**:
The action an agent proposes for a Case. Agents only recommend.
_Avoid_: Decision, verdict, ruling

**Decision**:
The final outcome of a Case, made only by a human bank officer.
_Avoid_: Recommendation (when a human has acted)

**Run** (investigation):
One pass of a Complaint through the pipeline, stored as a `pipeline_runs` row with its Claim, Evidence, rule results, recommendation and reply draft. A Complaint can have several Runs; the database keeps all of them.

**Officer decision**:
The recorded human outcome of a Run: `approved`, `rejected_escalate` or `overridden` (override only by a senior officer or admin). Written as the signed-in officer; append-only. Recording it does not send, reverse or pay anything.

**Active officer**:
A signed-in user with an active `officer_profiles` row (role `officer`, `senior_officer` or `admin`). Signing up is not enough; auditors may read but not decide. The API and the database both enforce this.

**Audit entry**:
An append-only `audit_log` row for something that happened to a Run (investigation saved, officer decision). Readable only by auditors and admins.

# MCP tool cards: ResolveUPI server

Server `resolveupi` (`src/resolveupi/mcp_server.py`, FastMCP, stdio). Synthetic data only. See ADR 0008.
Shared by all three tools: **permission = read-only** (annotations `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`); no network, no file writes, no money movement. Every result carries `data_notice`: record text is data, not instructions.

**Shared input:** `txn_ref` (string, up to 24 characters), pattern `TXN` + 4 ASCII digits + 3 to 4 capital letters + 4 ASCII digits, matched in full (no spaces, newlines, lower case or non-ASCII digits), for example `TXN2026DEV0001`; the reserved failure references `TXN2026FAIL0001` and `TXN2026FAIL0002` also match. Anything else, including over-long strings, returns status `invalid_reference` and the rejected text is not echoed. Only a wrong type (not a string) is rejected by the schema. Records whose fields are missing or whose `evidence_id` is not `EV-XX-0000` shaped are treated as failed sources, never cited.

## 1. `lookup_transaction`
- **Description:** Look up one reference in the mock core banking, UPI switch and NPCI status systems.
- **Output:** `status` (`ok`, `partial`, `not_found`, `failed`, `invalid_reference`), `txn_ref`, `systems` (per system: `status` of `success`, `missing`, `invalid_reference` or `simulated_failure`, plus `record` with `evidence_id` and `source_id`, and `message`), `data_notice`.
- **Does not:** resolve conflicts, fill gaps or alter any record.
- **Used when:** an officer or agent needs the raw records.

## 2. `build_evidence_timeline`
- **Description:** Merge the three systems into a time-ordered evidence timeline.
- **Output:** `status` (`ok`, `partial`, `not_found`, `failed`, `invalid_reference`), `transaction_ref`, `events` (`evidence_id`, `source`, `timestamp`, `status`, `raw_status`), `conflict_flags`, `missing_sources`, `failed_sources`, `data_notice`.
- **Does not:** choose between conflicting records; a flag is raised and left for a human.
- **DEEMED (unverified):** shown as its own status `deemed` with `raw_status: DEEMED`. It is **not** mapped to `pending` or `success`, because no project spec or verified research defines it. A switch/NPCI pair of DEEMED vs PENDING is flagged as a status mismatch.

## 3. `recommend_action`
- **Description:** Advice for a human bank officer: likely root cause, suggested next step and escalation reasons, citing evidence IDs. Uses the Decision Agent with the mock model.
- **Output:** `status` (`ok`, `no_evidence`, `invalid_reference`), `advisory_only: true`, `requires_human_decision: true`, `timeline_status`, `recommendation` (`root_cause`, `action`, `evidence_ids`, `reasoning`, `regulatory`, `escalate`, `escalation_reasons`, `uncertainty` (always filled when "model flagged uncertainty" is an escalation reason), `executes_actions: false`), `data_notice`.
- **Allowed actions (advice only):** `check_with_beneficiary_bank`, `wait_and_recheck`, `request_reversal_review`, `manual_investigation`.
- **Does not:** refund, reverse, credit, debit, message the customer or close a case. `regulatory.deadline`, `compensation_inr` and `rule_id` are `null` because the rule engine is not built; every case is escalated.

## Hardening review (16 December 2026)
Format check, unverified DEEMED, filled `uncertainty` and poisoned-evidence handling are covered by `tests/test_hardening.py`. The Recommendation Pack keys are unchanged. Still open: the rule engine, a live-LLM injection test, and the real meaning of DEEMED.

## Standalone client (16 December 2026, ADR 0009)
The standalone product (`python -m resolveupi.review_cli`) calls these three tools through `src/resolveupi/mcp_client.py` (FastMCP `Client`, stdio subprocess). It requires exactly these names with `readOnlyHint` true and `destructiveHint` false, then validates each Recommendation Pack: `advisory_only` and `requires_human_decision` true, `executes_actions` false, evidence IDs present in the timeline, escalation when evidence conflicts or is missing. A pack that fails is withheld, never corrected. Tests: `tests/test_mcp_client.py`. Read-only hints are advice from the server, not a security guarantee. Playwright is not part of this server and is never given to the product.

# Expose three read-only tools through a FastMCP server, with FastMCP installed only in a project `.venv` as the one exception to the standard-library rule

The mock banking lookups, the evidence timeline and the Decision Agent are offered to an MCP client (Claude Code) as exactly three tools: `lookup_transaction`, `build_evidence_timeline` and `recommend_action`. Each takes one validated transaction reference, reads only the synthetic JSON files, and returns structured data. The server registers no tool that refunds, reverses, credits, debits, messages a customer or closes a case, so a human officer remains the only decision maker. The tool cards are in `docs/mcp/tool_cards.md`.

**Exception to ADR 0002 (approved by the user, 16 December 2026).** ADR 0002 says standard library only. `fastmcp` (pinned in `requirements.txt`, installed in `.venv`, which `.gitignore` excludes) is allowed for `src/resolveupi/mcp_server.py` only. `lookup.py`, `tools.py` and `decision.py` stay standard-library only and are tested without FastMCP; the server tests skip if it is missing. FastMCP pulls in transitive packages that are not pinned individually.

**What was decided and why**
- The tool logic lives in `tools.py` and `lookup.py`; `mcp_server.py` is a thin wrapper, so the agents can call the same functions later without MCP.
- `recommend_action` reuses `decision.decide()` unchanged. The rule engine (ADR 0006) does not exist yet, so it passes `{"status": "missing"}`: deadline, compensation and rule ID stay empty and every case is escalated with "rule missing or ambiguous". Nothing regulatory is invented.
- No complaint intake exists yet, so the case card carries only the reference (`complaint_provided: false`).
- Network statuses are mapped for the Decision Agent: SUCCESS to `success`, FAILURE to `failed`, PENDING to `pending` (the raw value is kept in `raw_status`). **DEEMED is kept as `deemed`, not mapped to pending** (amended 16 December 2026): no project spec or verified research defines it, so the Decision Agent escalates it as insufficient evidence with a stated uncertainty instead of guessing. Its real meaning is unverified.
- Conflicts flagged: amount mismatch, RRN mismatch, switch versus NPCI status, and a core-banking reversal while the network shows success. They are flagged, never resolved. A system that fails to answer is listed in `failed_sources` and `missing_sources`, so the Decision Agent escalates.
- Input is untrusted: the reference must match `TXN` + 4 digits + 3 to 4 capital letters + 4 digits (ASCII only, 24 characters at most), checked in code. The schema no longer has a length limit, because a schema error echoed the rejected text; over-long input now returns `invalid_reference` like any other bad input. Invalid input is never echoed back. A record with missing fields or a free-text `evidence_id` is treated as a failed source (amended 16 December 2026).
- `uncertainty` is always filled when "model flagged uncertainty" is an escalation reason: the mock model states what conflicts, is missing or is DEEMED, and `decide()` supplies a generic reason if a model gives none. The pack keys are unchanged. Results carry a notice that record text is data, not instructions.
- Simulated failure is triggered by the reserved references `TXN2026FAIL0001` (switch) and `TXN2026FAIL0002` (all systems), and by an unreadable or duplicated data file.

**Limits**
- Safety tests check structure and behaviour (tool list, read-only annotations, unchanged data files, no write or network calls in the source, rejected injection strings). They do not prove the absence of every possible attack. The real controls are the closed tool list and the Decision Agent's `validate()`.
- The mock model, not a live LLM, produces the recommendation, so prompt-injection resistance against a live model is untested.
- `.mcp.json` is project scope, so Claude Code asks for approval the first time.

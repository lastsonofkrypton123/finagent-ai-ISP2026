# The standalone product talks to ResolveUPI only through a FastMCP client over a stdio subprocess

The standalone product (`src/resolveupi/review_cli.py`, a terminal demo) reaches the mock banking data only by starting the ResolveUPI MCP server as a subprocess (`sys.executable -m resolveupi.mcp_server`, project-relative paths) and calling its three read-only tools with the FastMCP `Client`: `lookup_transaction`, `build_evidence_timeline`, `recommend_action`. It does not import or call `tools.py`, `lookup.py`, `decision.py` or any rule code. It extends, and does not change, ADR 0008.

**Exception to ADR 0002, extended from ADR 0008 (user approval, 16 December 2026).** `fastmcp` is now also imported by `src/resolveupi/mcp_client.py`, the only product module that may import it. `investigation.py` and `review_cli.py` stay standard library only. No new dependency: `fastmcp==4.2.10` was already in `requirements.txt` and the project `.venv`.

**Modules**
- `mcp_client.py`: starts the server, discovers tools, calls them, one overall timeout (default 20 s). A bad server command, crash, timeout, wrong tool list or tool error each becomes a named state (`server_unavailable`, `server_timeout`, `server_rejected`, `tool_error`) with **no recommendation**.
- `investigation.py`: combines the three answers into one Investigation and decides its state: `invalid_reference`, `no_evidence`, `systems_unavailable`, `conflicting`, `partial`, `evidence_complete`, or `rejected_pack`. Evidence IDs, uncertainty, conflict flags and escalation reasons are copied exactly as the server sent them.
- `review_cli.py`: asks for a synthetic reference, prints the investigation and the Recommendation Pack, then lets an officer choose accept, escalate, reject or skip.

**Safety decisions**
- **Tool discovery is checked, but a read-only hint is not trusted as a control.** The client requires exactly the three expected names, `readOnlyHint` true, `destructiveHint` false, a single `txn_ref` parameter and no financial words in a name. Annotations are advice from the server, so the real controls are the closed name list, the launch of our own project server, and pack validation.
- **The pack is validated, never repaired.** `advisory_only` and `requires_human_decision` must be `true` and `executes_actions` must be `false`; root cause and action must be in the Decision Agent's closed lists; evidence IDs must be well formed and present in the timeline; a pack for another transaction is refused; conflicts, gaps or failed systems must be escalated; "model flagged uncertainty" needs a stated reason. Any failure withholds the whole recommendation (`rejected_pack`) and the CLI shows the problems and the evidence only.
- **No fabricated advice.** If the server is unavailable, slow, refused or sends a bad answer, nothing is recommended. An invalid reference is not echoed.
- **Human review only records.** The officer's choice is appended to `results/review_log.jsonl` with the reviewed recommendation and `executed_financial_action: false`. Nothing in the product can refund, reverse, credit, debit, message a customer or close a case. The log is a plain local JSON Lines file that anyone with access can edit: it is **not tamper-proof and not production-grade**. `results/` is Git-ignored.
- **DEEMED handling is unchanged.** DEEMED and response code DE stay unverified, are shown as `deemed`, and are escalated. The CLI adds a note saying so.
- **Playwright stays separate.** It is in `.mcp.json` for Claude Code development and regulatory research only. The product's server command never includes it and the product has no browser tool. A test checks both.
- Screenshots from the Playwright session are kept in `docs/evidence/screenshots/` with a README stating sources, capture date and limits. `.playwright-mcp/` (logs, snapshots) is Git-ignored.

**Tests (`tests/test_mcp_client.py`, 17 tests)**: a real subprocess against the real server; a controlled fake server (`tests/fixtures/fake_servers.py`) that returns sentinel values (so a passing test can only come from the server, because a parent-process patch does not reach a child process), bad packs, extra or non-read-only tools, a crash and a hang; a static check that the product modules import none of `tools`, `lookup`, `decision`, `rules`; review-log tests that use a temporary file, and a check that the real `results/` file and the mock data hashes are unchanged.

**Limits**
- The recommendation still comes from the mock model with no rule engine, so every case escalates with "rule missing or ambiguous".
- Pack validation duplicates the Decision Agent's allowed values on purpose (the client must not import `decision.py`); they must be kept in step.
- A stdio subprocess started from our own code is trusted to be our server. A modified server file would be trusted too; the client checks behaviour, not file integrity.
- The client sends one transaction reference per run and does not keep a connection open.
- The HTML approval screen, live LLM, further agents and rule engine are not built.

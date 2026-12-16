"""ResolveUPI MCP server: three read-only tools over synthetic UPI dispute data (ADR 0008).

Run (stdio):  .venv\\Scripts\\python.exe -m resolveupi.mcp_server   with PYTHONPATH=src
The server only registers the three tools below. It has no tool that refunds, reverses, credits,
debits, sends messages or closes cases, and the tools call code that cannot do those things.
"""
from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from . import tools

READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
# No max_length here on purpose: a schema error would echo the rejected text back. lookup.is_valid_ref
# enforces the strict format (and the 24-character cap), and invalid input returns "invalid_reference".
TxnRef = Annotated[str, Field(description="Transaction reference, e.g. TXN2026DEV0001 (TXN + year + 3-4 capital letters + 4 digits)")]

mcp = FastMCP("resolveupi")


@mcp.tool(annotations=READ_ONLY, description=(
    "Read-only. Look up one UPI transaction reference in the three mock systems (core banking, UPI switch, "
    "NPCI status). Returns each system's record or an explicit status: success, missing, invalid_reference, "
    "simulated_failure. Conflicts are not resolved. Synthetic data only."))
def lookup_transaction(txn_ref: TxnRef) -> dict:
    return tools.lookup_transaction(txn_ref)


@mcp.tool(annotations=READ_ONLY, description=(
    "Read-only. Merge the three systems' records for one reference into an evidence timeline with evidence IDs, "
    "conflict flags and missing or failed sources. Does not resolve conflicts or fill gaps."))
def build_evidence_timeline(txn_ref: TxnRef) -> dict:
    return tools.build_evidence_timeline(txn_ref)


@mcp.tool(annotations=READ_ONLY, description=(
    "Read-only advice for a human bank officer: likely root cause and suggested next step, citing evidence IDs. "
    "Cannot refund, reverse, credit, debit, message the customer or close a case. Deadline and compensation are "
    "left empty because the rule engine is not available. A human officer makes every decision."))
def recommend_action(txn_ref: TxnRef) -> dict:
    return tools.recommend_action(txn_ref)


if __name__ == "__main__":
    mcp.run()

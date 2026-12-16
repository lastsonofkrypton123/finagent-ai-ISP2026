"""Controlled MCP servers for client integration tests. Run as: python fake_servers.py MODE

They import only fastmcp, never resolveupi, so a test can prove the client reports what the SERVER sent
(sentinel values) rather than what the project's own Python functions would compute. Synthetic values only.
"""
import sys
import time

from fastmcp import FastMCP

MODE = sys.argv[1] if len(sys.argv) > 1 else "sentinel"
RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
REF = "TXN2026SENT0001"


def timeline(conflict=False):
    ev = [{"evidence_id": "EV-CBS-9001", "source": "core_banking", "timestamp": "2026-01-01T10:00:00+05:30",
           "status": "debit_posted", "raw_status": "POSTED"},
          {"evidence_id": "EV-SW-9001", "source": "upi_switch", "timestamp": "2026-01-01T10:00:01+05:30",
           "status": "success", "raw_status": "SUCCESS"}]
    return {"status": "partial" if conflict else "ok", "transaction_ref": REF, "events": ev,
            "conflict_flags": ["SENTINEL-CONFLICT-FLAG"] if conflict else [], "missing_sources": [],
            "failed_sources": [], "data_notice": "synthetic"}


def pack(**over):
    rec = {"transaction_ref": REF, "root_cause": "insufficient_evidence", "action": "manual_investigation",
           "evidence_ids": ["EV-CBS-9001", "EV-SW-9001"], "reasoning": "SENTINEL-REASONING",
           "regulatory": {"status": "missing", "rule_id": None, "currency_status": None, "demo_only": None,
                          "deadline": None, "compensation_inr": None},
           "escalate": True, "escalation_reasons": ["SENTINEL-ESCALATION"], "uncertainty": "SENTINEL-UNCERTAINTY",
           "executes_actions": False}
    top = {"advisory_only": True, "requires_human_decision": True, "timeline_status": "ok", "status": "ok",
           "data_notice": "synthetic", "recommendation": rec}
    for k, v in over.items():
        if k.startswith("rec_"):
            rec[k[4:]] = v
        elif v is None:
            top.pop(k, None)
        else:
            top[k] = v
    return top


if MODE == "crash":
    sys.exit(3)
if MODE == "noisy_crash":
    from pathlib import Path
    print(f"Traceback: failed in {Path.home()}\\secret_module.py", file=sys.stderr)
    print("config loaded API_KEY=sk-FAKEFAKEFAKE12345 token: abc123", file=sys.stderr)
    print("boot error\x1b[31m done", file=sys.stderr)
    sys.exit(3)

mcp = FastMCP("fake-resolveupi")


def ro_tool(name, fn):
    mcp.tool(name=name, annotations=RO)(fn)


def sentinel_or_hang(value):
    def fn(txn_ref: str) -> dict:
        if MODE == "hang":
            time.sleep(600)
        return value
    return fn


conflict = MODE == "conflict"
bad = {"flag_false": pack(advisory_only=False), "no_human_flag": pack(requires_human_decision=None),
       "executes": pack(rec_executes_actions=True), "wrong_ref": pack(rec_transaction_ref="TXN2026OTHR0001"),
       "bad_evidence": pack(rec_evidence_ids=["EV-CBS-1234"]), "no_uncertainty": pack(rec_uncertainty="", rec_escalation_reasons=["model flagged uncertainty"]),
       "bad_action": pack(rec_action="refund_customer"),
       "no_escalate": pack(rec_escalate=False, rec_escalation_reasons=[])}
the_pack = bad.get(MODE) or pack()
ro_tool("lookup_transaction", sentinel_or_hang({"status": "ok", "txn_ref": REF, "systems": {}, "data_notice": "synthetic"}))
ro_tool("build_evidence_timeline", sentinel_or_hang(timeline(conflict)))
ro_tool("recommend_action", sentinel_or_hang(the_pack))

if MODE == "extra_tool":
    mcp.tool(name="refund_transaction", annotations=RO)(lambda txn_ref: {"status": "ok"})
if MODE == "not_read_only":
    mcp.tool(name="lookup_transaction", annotations={"readOnlyHint": False})(lambda txn_ref: {"status": "ok"})

if __name__ == "__main__":
    mcp.run()

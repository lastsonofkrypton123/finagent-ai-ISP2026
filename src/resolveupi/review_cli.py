"""Standalone terminal demo: investigate a synthetic UPI transaction through MCP and record an officer's review.

Run (PowerShell, from the project folder):
    $env:PYTHONPATH='src'; .\\.venv\\Scripts\\python.exe -m resolveupi.review_cli

Advisory only. This program cannot refund, reverse, credit, debit, message a customer or close a case; the
review step only appends the officer's choice to a local JSON Lines file (results/review_log.jsonl). That
file is a plain local record: anyone with access can edit it. It is NOT tamper-proof and NOT production-grade.
Synthetic data only.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import investigation, mcp_client

DEFAULT_LOG = mcp_client.PROJECT_ROOT / "results" / "review_log.jsonl"
BANNER = "ADVISORY ONLY. Nothing is executed. A human officer makes every decision. Synthetic data only."
DECISIONS = {"a": "accept_for_manual_investigation", "e": "escalate", "r": "reject_recommendation"}
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def clean(value, limit=300):
    """Record text is untrusted data: drop control characters and cap the length before printing."""
    return _CONTROL.sub("?", str(value))[:limit]


def render(inv, out=print):
    out("=" * 72)
    out(BANNER)
    out("=" * 72)
    state = inv["state"]
    out(f"Investigation state: {state}")
    if inv["txn_ref"]:
        out(f"Transaction: {clean(inv['txn_ref'])}")
    if inv["message"]:
        out(clean(inv["message"], 500))
    if inv.get("diagnostic"):
        out("Server diagnostics (last lines, paths and secrets redacted):")
        for line in inv["diagnostic"]:
            out("  | " + clean(line))
    for note in inv["notes"]:
        out("NOTE: " + note)
    tl = inv["timeline"]
    if tl and state != "invalid_reference":
        out("\nEvidence timeline:")
        for e in tl.get("events", []):
            out(f"  {clean(e.get('timestamp'))}  {clean(e.get('source')):<13} {clean(e.get('raw_status')):<10} [{clean(e.get('evidence_id'))}]")
        if not tl.get("events"):
            out("  (no evidence found)")
        for label, key in (("Conflict flags", "conflict_flags"), ("Missing sources", "missing_sources"),
                           ("Failed sources", "failed_sources")):
            if tl.get(key):
                out(f"  {label}: " + "; ".join(clean(x) for x in tl[key]))
    if inv["pack_problems"]:
        out("\nRecommendation WITHHELD. Safety validation failed:")
        for p in inv["pack_problems"]:
            out("  - " + clean(p))
    pack = inv["pack"]
    if pack and state != "invalid_reference":
        rec = pack["recommendation"]
        out("\nRecommendation Pack (advice for the officer, not an action):")
        out(f"  Root cause : {clean(rec['root_cause'])}")
        out(f"  Suggested  : {clean(rec['action'])}")
        out(f"  Evidence   : {', '.join(clean(i) for i in rec['evidence_ids']) or '(none)'}")
        out(f"  Escalate   : {rec['escalate']}")
        for r in rec["escalation_reasons"]:
            out("    - " + clean(r))
        if rec.get("uncertainty"):
            out(f"  Uncertainty: {clean(rec['uncertainty'], 500)}")
        reg = rec.get("regulatory") or {}
        out(f"  Rule/deadline/compensation: {reg.get('status')} / {reg.get('deadline')} / {reg.get('compensation_inr')}"
            " (rule engine not built)")
        out(f"  advisory_only={pack['advisory_only']}  requires_human_decision={pack['requires_human_decision']}"
            f"  executes_actions={rec['executes_actions']}")
    out("")


def record_review(log_path, inv, officer, decision_key, note=""):
    """Append the officer's decision. This is the ONLY thing the review step does."""
    entry = {"recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "txn_ref": inv["txn_ref"], "investigation_state": inv["state"], "officer": clean(officer, 60),
             "decision": DECISIONS[decision_key], "note": clean(note, 500),
             "recommendation_reviewed": inv["pack"]["recommendation"], "executed_financial_action": False}
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def review(inv, log_path, input_fn=input, out=print):
    if not inv["pack"] or inv["state"] == "invalid_reference":
        out("No recommendation to review. Nothing recorded.")
        return None
    out("Officer review. Your choice is only recorded; no financial action is taken or requested.")
    out("  [a] accept recommendation (continue manual investigation)  [e] escalate  [r] reject recommendation  [s] skip")
    try:
        choice = input_fn("Decision: ").strip().lower()
        if choice not in DECISIONS:
            out("Skipped. Nothing recorded.")
            return None
        officer = input_fn("Officer name or initials (synthetic demo): ").strip() or "demo-officer"
        note = input_fn("Note (optional): ")
    except EOFError:
        out("No input. Nothing recorded.")
        return None
    entry = record_review(log_path, inv, officer, choice, note)
    out(f"Recorded '{entry['decision']}' in {log_path}. This local file is not tamper-proof. No financial action was taken.")
    return entry


def main(argv=None, input_fn=input, out=print):
    p = argparse.ArgumentParser(description="ResolveUPI standalone investigation (advisory only, synthetic data).")
    p.add_argument("--ref", help="synthetic transaction reference, e.g. TXN2026DEV0001 (asked for if omitted)")
    p.add_argument("--log", default=str(DEFAULT_LOG), help="review log path (default results/review_log.jsonl)")
    p.add_argument("--timeout", type=float, default=mcp_client.DEFAULT_TIMEOUT)
    p.add_argument("--server-python", help="Python executable that starts the MCP server (for failure demos and tests)")
    args = p.parse_args(argv)
    try:
        ref = args.ref if args.ref is not None else input_fn("Synthetic transaction reference: ").strip()
    except EOFError:
        out("No reference given.")
        return 2
    spec = mcp_client.ServerSpec()
    if args.server_python:
        spec.command = args.server_python
    inv = mcp_client.investigate(ref, spec=spec, timeout=args.timeout)
    render(inv, out)
    review(inv, args.log, input_fn, out)
    return 1 if inv["state"] in investigation.NO_RECOMMENDATION else 0


if __name__ == "__main__":
    sys.exit(main())

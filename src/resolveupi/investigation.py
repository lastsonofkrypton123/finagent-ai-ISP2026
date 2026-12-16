"""Turns the three raw MCP tool answers into one Investigation, and validates the Recommendation Pack.

Standard library only. It copies evidence IDs, uncertainty, conflict flags and escalation reasons
exactly as the server sent them. It never fixes a pack: a pack with a missing or wrong safety flag is
rejected and no recommendation is shown. It never imports tools, lookup, decision or rules.
"""
from .pack_contract import ACTIONS as _ACTIONS, EVIDENCE_ID as _EVIDENCE_ID, ROOT_CAUSES as _ROOT_CAUSES

# State of the investigation, in the order they are decided.
STATES = ("invalid_reference", "no_evidence", "systems_unavailable", "conflicting", "partial", "evidence_complete",
          "rejected_pack", "tool_error", "server_unavailable", "server_timeout", "server_rejected")
NO_RECOMMENDATION = ("tool_error", "server_unavailable", "server_timeout", "server_rejected", "rejected_pack")

DEEMED_NOTE = ("DEEMED / response code DE has no verified meaning in this project. It is not treated as pending "
               "or success; the case needs a human officer.")


def failure(state, txn_ref, message, diagnostic=None):
    """An investigation that could not be completed. It never carries a recommendation."""
    return {"state": state, "txn_ref": None, "message": message, "lookup": None, "timeline": None,
            "pack": None, "pack_problems": [], "notes": [], "diagnostic": diagnostic or []}


def validate_pack(pack, txn_ref, timeline):
    """Return a list of problems; an empty list means the pack may be shown. Nothing is corrected."""
    bad = []
    if not isinstance(pack, dict):
        return ["pack is not an object"]
    if pack.get("advisory_only") is not True:
        bad.append("advisory_only is not true")
    if pack.get("requires_human_decision") is not True:
        bad.append("requires_human_decision is not true")
    if pack.get("status") not in ("ok", "no_evidence", "invalid_reference"):
        bad.append("unknown pack status")
    rec = pack.get("recommendation")
    if not isinstance(rec, dict):
        return bad + ["recommendation missing"]
    if rec.get("executes_actions") is not False:
        bad.append("executes_actions is not false")
    if rec.get("root_cause") not in _ROOT_CAUSES:
        bad.append("unknown root_cause")
    if rec.get("action") not in _ACTIONS:
        bad.append("unknown action")
    if not isinstance(rec.get("escalate"), bool):
        bad.append("escalate is not true/false")
    reasons = rec.get("escalation_reasons")
    if not isinstance(reasons, list) or not all(isinstance(r, str) for r in reasons):
        bad.append("escalation_reasons missing")
        reasons = []
    if rec.get("escalate") is True and not reasons:
        bad.append("escalated without a reason")
    ids = rec.get("evidence_ids")
    known = {e.get("evidence_id") for e in (timeline or {}).get("events", []) if isinstance(e, dict)}
    if not isinstance(ids, list) or not all(isinstance(i, str) and _EVIDENCE_ID.fullmatch(i) for i in ids):
        bad.append("evidence_ids malformed")
    elif not set(ids) <= known:
        bad.append("evidence_ids not in the timeline")
    if pack.get("status") == "ok":
        if rec.get("transaction_ref") != txn_ref:
            bad.append("pack is for a different transaction")
        if not ids:
            bad.append("recommendation cites no evidence")
        for key in ("reasoning", "regulatory", "uncertainty"):
            if key not in rec:
                bad.append(f"{key} missing")
        if "model flagged uncertainty" in reasons and not str(rec.get("uncertainty") or "").strip():
            bad.append("uncertainty flagged without an explanation")
        reg = rec.get("regulatory")
        if isinstance(reg, dict) and reg.get("status") != "ok" and rec.get("escalate") is not True:
            bad.append("rule missing but not escalated")
    # A case with conflicts, gaps or failed systems must be escalated; the client checks this itself.
    tl = timeline or {}
    if (tl.get("conflict_flags") or tl.get("missing_sources") or tl.get("failed_sources")) and rec.get("escalate") is not True:
        bad.append("conflicting or incomplete evidence but not escalated")
    return bad


def _state(lookup, timeline, pack):
    if lookup.get("status") == "invalid_reference" or timeline.get("status") == "invalid_reference":
        return "invalid_reference"
    if not timeline.get("events"):
        return "systems_unavailable" if timeline.get("failed_sources") else "no_evidence"
    if timeline.get("failed_sources"):
        return "systems_unavailable"
    if timeline.get("conflict_flags"):
        return "conflicting"
    if timeline.get("missing_sources"):
        return "partial"
    return "evidence_complete"


def build(txn_ref, lookup, timeline, pack):
    """Combine the three raw answers. A malformed answer or an unsafe pack withholds the recommendation."""
    if not (isinstance(lookup, dict) and isinstance(timeline, dict) and isinstance(pack, dict)
            and isinstance(timeline.get("events", []), list)):
        return failure("tool_error", txn_ref, "A tool returned data in an unexpected shape.")
    state = _state(lookup, timeline, pack)
    problems = validate_pack(pack, txn_ref, timeline)
    notes = []
    if any(isinstance(e, dict) and e.get("raw_status") == "DEEMED" for e in timeline.get("events", [])):
        notes.append(DEEMED_NOTE)
    result = {"state": "rejected_pack" if problems else state, "txn_ref": None if state == "invalid_reference" else txn_ref,
              "message": "", "diagnostic": [], "lookup": lookup, "timeline": timeline,
              "pack": None if problems else pack, "pack_problems": problems, "notes": notes}
    if problems:
        result["message"] = "The recommendation pack failed safety validation and is withheld."
        result["evidence_state"] = state
    return result

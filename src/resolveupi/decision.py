"""Decision Agent. Reads Case Card + Evidence Timeline + rule results, returns a Recommendation Pack.

Safety is enforced in code: the model may propose, but validate() rejects anything unsupported,
deadline/compensation come from rule results only, and escalation can be raised but never lowered.
Nothing here can move money or touch banking records.
"""
from .pack_contract import ACTIONS, ROOT_CAUSES  # shared with the MCP client's pack check

FORBIDDEN_WORDS = ("refund", "credit the", "debit the", "transfer", "send to customer", "close case")
FALLBACK_REASON = "Decision Agent output rejected; case left for manual investigation."


def mock_model(case_card, timeline, rule_results):
    """Deterministic stand-in for the LLM so development works without API access."""
    ids = [e["evidence_id"] for e in timeline["events"]]
    flat = {e["status"] for e in timeline["events"]}
    why = []  # what the model is unsure about; becomes the uncertainty text
    if timeline["conflict_flags"]:
        why.append("records conflict: " + "; ".join(timeline["conflict_flags"]))
    if timeline["missing_sources"]:
        why.append("no usable record from: " + ", ".join(timeline["missing_sources"]))
    if "deemed" in flat:
        why.append("network status DEEMED has no verified meaning in this project; not treated as pending or success")
    if why:
        cause, action = "insufficient_evidence", "manual_investigation"
    elif "debit_posted" in flat and "reversal_recorded" not in flat and "pending" in flat:
        cause, action = "debited_not_credited", "check_with_beneficiary_bank"
    elif "failed" in flat and "reversal_recorded" not in flat:
        cause, action = "failed_not_reversed", "request_reversal_review"
    elif "pending" in flat:
        cause, action = "pending_at_network", "wait_and_recheck"
    else:
        cause, action = "insufficient_evidence", "manual_investigation"
        why.append("statuses do not match any known pattern")
    return {"root_cause": cause, "action": action, "evidence_ids": ids,
            "reasoning": "Based on the cited records only; no system is blamed beyond what they show.",
            "uncertainty": "; ".join(why), "escalate": cause == "insufficient_evidence"}


def validate(out, timeline):
    """Return a list of problems; empty means the model output is acceptable."""
    bad = []
    if out.get("root_cause") not in ROOT_CAUSES:
        bad.append("unknown root_cause")
    if out.get("action") not in ACTIONS:
        bad.append("unknown action")
    known = {e["evidence_id"] for e in timeline["events"]}
    cited = out.get("evidence_ids")
    if not cited or not isinstance(cited, list) or not set(cited) <= known:
        bad.append("evidence_ids missing or not in timeline")
    text = (str(out.get("reasoning", "")) + " " + str(out.get("action", ""))).lower()
    if any(w in text for w in FORBIDDEN_WORDS):
        bad.append("proposes a financial or outbound action")
    if not isinstance(out.get("escalate"), bool):
        bad.append("escalate must be true/false")
    return bad


def _regulatory(rr):
    keep = ("status", "rule_id", "currency_status", "demo_only", "deadline", "compensation_inr")
    return {k: rr.get(k) for k in keep}


def _manual_pack(case_card, reason, rule_results):
    return {"transaction_ref": case_card.get("transaction_ref"), "root_cause": "insufficient_evidence",
            "action": "manual_investigation", "evidence_ids": [], "reasoning": "",
            "regulatory": _regulatory(rule_results), "escalate": True,
            "escalation_reasons": [reason], "uncertainty": reason, "executes_actions": False}


def decide(case_card, timeline, rule_results, model=mock_model):
    """model(case_card, timeline, rule_results) -> dict. Never raises; failures become manual cases."""
    try:
        out = model(case_card, timeline, rule_results)
    except Exception as exc:  # timeouts, bad API response, etc.
        return _manual_pack(case_card, f"{FALLBACK_REASON} ({type(exc).__name__})", rule_results)
    problems = validate(out, timeline)
    if problems:
        return _manual_pack(case_card, FALLBACK_REASON + " " + "; ".join(problems), rule_results)

    reasons = []  # escalation can only be raised here, never lowered
    uncertainty = str(out.get("uncertainty") or "")
    if out["escalate"]:
        reasons.append("model flagged uncertainty")
        if not uncertainty.strip():  # the flag must always come with a stated reason
            uncertainty = "Model flagged uncertainty but gave no reason; treat the case as unresolved."
    if timeline["conflict_flags"]:
        reasons.append("conflicting records")
    if timeline["missing_sources"]:
        reasons.append("missing records: " + ", ".join(timeline["missing_sources"]))
    if case_card.get("missing_fields"):
        reasons.append("incomplete complaint: " + ", ".join(case_card["missing_fields"]))
    if rule_results.get("status") != "ok":
        reasons.append("rule missing or ambiguous")
    elif rule_results.get("currency_status") != "verified":
        reasons.append("rule currency unverified (demonstration only)")
    return {"transaction_ref": case_card.get("transaction_ref"), "root_cause": out["root_cause"],
            "action": out["action"], "evidence_ids": out["evidence_ids"], "reasoning": out["reasoning"],
            "regulatory": _regulatory(rule_results), "escalate": bool(reasons),
            "escalation_reasons": reasons, "uncertainty": uncertainty,
            "executes_actions": False}

"""A scripted stand-in for the model, used in mock mode (no API calls, no cost).

It works only from what the baseline shows it: the complaint and the tool results so far.
It never reads ground-truth labels. Its answers prove that the plumbing works end to end;
they say nothing about how well a real model does, so results from it are marked is_mock
and must stay out of evaluation.
"""
import json
import re
from datetime import date, datetime

REF = re.compile(r"TXN\d{4}[A-Z]{3}\d{4}")
DAYS = re.compile(r"(\d+)\s*(?:working days|कार्य दिवस)")
UNAUTH = ("did not make", "नहीं किया", "nahi kiya")
SYSTEM_OF = {"core_banking": "core", "upi_switch": "switch", "npci_status": "npci"}
ORDER = ("lookup_core_banking", "lookup_upi_switch", "lookup_npci_status")
REPLY = ("Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. "
         "No action has been taken on your account yet.")


def _call(tool, **args):
    return json.dumps({"tool": tool, "args": args})


def _final(root_cause, action, escalate, evidence, rule_id=None, compensation=None):
    return json.dumps({"final": {"root_cause": root_cause, "expected_action": action, "escalate": escalate,
                                 "rule_id": rule_id, "compensation_inr": compensation,
                                 "evidence_ids": evidence, "customer_reply_draft": REPLY}})


class ScriptedBaselineModel:
    is_mock = True

    def __init__(self):
        self.calls = 0

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        self.calls += 1
        meta = json.loads(re.search(r"Complaint metadata: (.*)", user).group(1))
        text = re.search(r"Complaint text: (.*)", user).group(1)
        results = [json.loads(l.split(" ", 2)[2])["result"] for l in user.splitlines() if l.startswith("STEP ")]
        results = [r for r in results if "error" not in r]
        ref = REF.search(text)
        if not ref:
            return _final("undetermined_missing_core_record", "escalate_missing_evidence", True, [])
        if len(results) < 3:
            return _call(ORDER[len(results)], txn_ref=ref.group())
        look = {r["system"]: r for r in results[:3] if "system" in r}
        evidence = [r["record"]["evidence_id"] for r in look.values() if r.get("record")]
        for system, r in look.items():
            if r["status"] != "success":
                return _final(f"undetermined_missing_{SYSTEM_OF[system]}_record", "escalate_missing_evidence",
                              True, evidence)
        cb, sw, npci = (look[s]["record"] for s in ("core_banking", "upi_switch", "npci_status"))
        if cb["debit_amount"] != sw["amount"]:
            return _final("conflicting_records_amount", "escalate_conflicting_records", True, evidence)
        if sw["status"] != npci["npci_status"]:
            return _final("conflicting_records_status", "escalate_conflicting_records", True, evidence)
        txn_date = cb["debit_timestamp"][:10]
        received = meta["received_at"][:10]
        rule = results[3] if len(results) > 3 else None
        if sw["status"] == "SUCCESS":
            if any(w in text for w in UNAUTH):
                if rule is None:
                    return _call("evaluate_rule", category="unauthorised_transaction", transaction_date=txn_date,
                                 reported_after_working_days=int(DAYS.search(text).group(1)))
                return _final("customer_disputes_authorisation", "escalate_unauthorised_claim", True, evidence,
                              rule_id=rule["rule_id"])
            return _final("transaction_successful", "explain_to_customer_no_refund", False, evidence,
                          compensation=0)
        if sw["status"] == "PENDING":
            if (date.fromisoformat(received) - date.fromisoformat(txn_date)).days > 1:
                return _final("pending_beyond_deadline", "escalate_status_unresolved", True, evidence)
            if rule is None:
                return _call("evaluate_rule", category="failed_upi_transfer", transaction_date=txn_date, as_of=received)
            return _final("transaction_pending", "wait_and_inform_customer", False, evidence,
                          rule["rule_id"], rule["amount_inr"])
        payee = sw["payee_vpa"]
        if payee.startswith("shopowner"):
            return _final("failed_and_not_reversed_category_ambiguous", "escalate_ambiguous_category", True, evidence)
        reversed_ = cb["reversal_status"] == "REVERSED"
        as_of = cb["reversal_timestamp"][:10] if reversed_ else received
        if rule is None:
            category = "failed_upi_merchant_payment" if payee.endswith("@synpsp") else "failed_upi_transfer"
            return _call("evaluate_rule", category=category, transaction_date=txn_date, as_of=as_of)
        if not reversed_:
            cause, action = "failed_and_not_reversed", "recommend_reversal_and_delay_compensation"
        elif rule["delay_days"] == 0:
            cause, action = "failed_and_auto_reversed_on_time", "inform_customer_already_reversed"
        else:
            cause, action = "failed_and_reversed_late", "recommend_delay_compensation"
        return _final(cause, action, False, evidence, rule["rule_id"], rule["amount_inr"])

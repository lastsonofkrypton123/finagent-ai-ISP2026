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


# ---------------------------------------------------------------------------------------------
# Scripted stand-ins for the three agents' models, used in mock mode (no API calls, no cost).
# They work only from what the agent shows them, never from ground-truth labels, and prove the
# plumbing end to end; they say nothing about how well a real model does.

_INTAKE_REF = re.compile(r"TXN\d{4}[A-Z]{3}\d{4}")
_INTAKE_AMOUNT = re.compile(r"(?:Rs\.?|\u20b9|INR)\s?(\d[\d,]*)", re.IGNORECASE)
_INTAKE_DATE = re.compile(r"\d{1,2}\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", re.IGNORECASE)
_INTAKE_WORDS = re.compile(r"\b(?:today|yesterday|aaj|kal|parson)\b", re.IGNORECASE)
_UNAUTHORISED = re.compile(r"did not make|nahi kiya|\u0928\u0939\u0940\u0902 \u0915\u093f\u092f\u093e", re.IGNORECASE)
_PENDING = re.compile(r"pending|atka|\u0932\u0902\u092c\u093f\u0924|\u092a\u0947\u0902\u0921\u093f\u0902\u0917", re.IGNORECASE)
_FAILED = re.compile(r"fail\w*|\u092b\u0947\u0932|\u0935\u093f\u092b\u0932|\u0905\u0938\u092b\u0932|\u0ab8\u0aab\u0ab3 \u0aa8|\u0aab\u0ac7\u0a87\u0ab2|\u0aa8\u0abf\u0ab7\u0acd\u0aab\u0ab3", re.IGNORECASE)
_NOT_RECEIVED = re.compile(r"did not get the money|not received|paisa nahi mila|\u0928\u0939\u0940\u0902 \u092e\u093f\u0932\u0947", re.IGNORECASE)
_LANGUAGE_NAMES = {"hi": "Hindi", "gu": "Gujarati", "hinglish": "Hinglish", "en": "English"}


class ScriptedIntakeModel:
    """Reads the complaint with regular expressions and returns a quoted Claim in the Intake Agent's format."""
    is_mock = True

    def __call__(self, complaint: str, metadata: dict) -> dict:
        def field(match, value=None):
            return {"value": value if value is not None else match.group(0), "quote": match.group(0)} if match else None

        ref, amount, when = _INTAKE_REF.search(complaint), _INTAKE_AMOUNT.search(complaint), _INTAKE_DATE.search(complaint) or _INTAKE_WORDS.search(complaint)
        kind = ((_UNAUTHORISED.search(complaint), "wrongly_debited"), (_PENDING.search(complaint), "pending"),
                (_FAILED.search(complaint), "failed"), (_NOT_RECEIVED.search(complaint), "failed"))
        hit = next(((m, v) for m, v in kind if m), None)
        category = {"value": hit[1], "quote": hit[0].group(0)} if hit else {"value": "ambiguous", "quote": None}
        claim = {
            "complaint_id": metadata["complaint_id"], "received_at": metadata["received_at"],
            "transaction_ref": field(ref),
            "amount": field(amount, int(amount.group(1).replace(",", "")) if amount else None),
            "date_phrase": field(when),
            "claimed_category": category,
            "summary_en": "Customer reports a problem with a UPI payment.",
            "language": _LANGUAGE_NAMES.get(metadata.get("language_hint"), "English"),
            "multiple_transactions": False, "instruction_attempt": False,
        }
        claim["missing_fields"] = [k for k in ("transaction_ref", "amount", "date_phrase") if claim[k] is None]
        return claim


class ScriptedDecisionModel:
    """Applies the same plain decision script as the baseline's scripted model, but to the Evidence and rule results."""
    is_mock = True

    @staticmethod
    def _answer(cause, action, escalate, evidence_ids, rule_id=None, compensation=None, why=""):
        return json.dumps({"root_cause": cause, "expected_action": action, "escalate": escalate, "rule_id": rule_id,
                           "compensation_inr": compensation, "evidence_ids": evidence_ids, "reasoning": why})

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        def block(name):
            return json.loads(re.search(rf"^{name}: (.*)$", user, re.MULTILINE).group(1))
        claim, evidence, rules = block("CLAIM_JSON"), block("EVIDENCE_JSON"), block("RULES_JSON")
        ids, facts, answer = evidence["evidence_ids"], evidence["facts"], self._answer
        for key, kind in (("missing_sources", "missing"), ("unavailable_sources", "missing")):
            if evidence[key]:
                return answer(f"undetermined_missing_{SYSTEM_OF[evidence[key][0]]}_record", "escalate_missing_evidence", True, ids,
                              why="A record is missing, so the evidence cannot settle the case.")
        if evidence["invalid_reference"]:
            return answer("undetermined_missing_core_record", "escalate_missing_evidence", True, ids, why="The reference is not valid.")
        if evidence["conflicts"]:
            code = evidence["conflicts"][0]["code"]
            return answer("conflicting_records_amount" if code == "amount_mismatch" else "conflicting_records_status",
                          "escalate_conflicting_records", True, ids, why="The records disagree; a person must resolve it.")
        if claim.get("claimed_category") in (None, "ambiguous", "out_of_scope"):
            return answer("failed_and_not_reversed_category_ambiguous", "escalate_ambiguous_category", True, ids, why="The category is unclear.")
        status = facts.get("switch_status")
        if status == "SUCCESS":
            if claim["claimed_category"] == "wrongly_debited":
                return answer("customer_disputes_authorisation", "escalate_unauthorised_claim", True, ids,
                              rules[0]["rule_id"] if rules else None, why="The customer says they did not authorise a successful payment.")
            return answer("transaction_successful", "explain_to_customer_no_refund", False, ids, None, 0,
                          "All records show the payment succeeded.")
        if status == "PENDING":
            if not rules:
                return answer("pending_beyond_deadline", "escalate_status_unresolved", True, ids, why="Pending for more than a day.")
            rule = rules[0]
            return answer("transaction_pending", "wait_and_inform_customer", False, ids, rule["rule_id"], rule["amount_inr"],
                          "The payment is pending within the allowed time.")
        if len(rules) != 1 or rules[0]["status"] != "calculated":
            return answer("failed_and_not_reversed_category_ambiguous", "escalate_ambiguous_category", True, ids,
                          why="The rule cannot be applied without a person choosing the category.")
        rule = rules[0]
        if facts.get("reversal_status") != "REVERSED":
            return answer("failed_and_not_reversed", "recommend_reversal_and_delay_compensation", False, ids,
                          rule["rule_id"], rule["amount_inr"], "The payment failed and has not been reversed.")
        if rule["delay_days"] == 0:
            return answer("failed_and_auto_reversed_on_time", "inform_customer_already_reversed", False, ids,
                          rule["rule_id"], rule["amount_inr"], "The payment failed and was reversed on time.")
        return answer("failed_and_reversed_late", "recommend_delay_compensation", False, ids,
                      rule["rule_id"], rule["amount_inr"], "The payment failed and was reversed late.")


class ScriptedReplyModel:
    """A fixed acknowledgement, whatever the language: proves the Communication step runs without a model."""
    is_mock = True

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        return "Thank you for contacting us. Your complaint is under review and the bank will update you."

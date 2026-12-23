"""The Decision checks on INVENTED bank records, without any answer label.

Every combination of statuses, reversal, payee kind, amounts, gaps and claim is built here, run through the real Evidence
module and rule planner, and every possible answer is offered to `validate`. What is asserted must hold for whatever is
accepted, so the checks cannot be passing by matching the development answer key.
"""
import itertools
import json
import unittest

from resolveupi.agents.decision import decide, must_escalate, validate
from resolveupi.evidence import gather_evidence
from resolveupi.lookup import SYSTEMS, MockBanking
from resolveupi.orchestrator import plan_rules
from resolveupi.rules import CALCULATED, RuleEngine
from resolveupi.vocab import ACTIONS, ROOT_CAUSES

REF, RECEIVED, ENGINE = "TXN2030ZZZ0001", "2026-11-20", RuleEngine()
PAYEES = {"person": "someone@okbank", "merchant": "store@synpsp", "either": "shopowner.zz@okbank"}


def case(switch="FAILURE", npci=None, reversal="NONE", payee="person", npci_missing=False, core_amount=700,
         day="2026-11-10", category="failed"):
    ids = {s: f"EV-INVENTED-{s}" for s in SYSTEMS}
    records = {
        "core_banking": {"debit_amount": core_amount, "debit_timestamp": day + "T10:00:00+05:30", "debit_status": "SUCCESS",
                         "reversal_status": reversal,
                         "reversal_timestamp": "2026-11-19T10:00:00+05:30" if reversal == "REVERSED" else None},
        "upi_switch": {"amount": 700, "status": switch, "payee_vpa": PAYEES[payee], "response_code": None},
        "npci_status": {"npci_status": npci or switch, "settlement_status": "NOT_SETTLED"},
    }
    bank = MockBanking()
    bank._records = {s: {REF: {**records[s], "txn_ref": REF, "evidence_id": ids[s]}} for s in SYSTEMS}
    if npci_missing:
        bank._records["npci_status"] = {}
    claim = {"transaction_ref": {"value": REF}, "amount": {"value": 700}, "claimed_category": {"value": category}}
    evidence = gather_evidence(REF, bank)
    rules = plan_rules(claim, evidence, RECEIVED, ENGINE)
    return claim, evidence.to_dict(), rules


def accepted(claim, evidence, rules):
    """Every (cause, action, escalate, compensation) the checks let through."""
    forced = must_escalate(evidence, rules, claim)
    money = [(None, None), (0, None), (999999, None)] + [(r["amount_inr"], r["rule_id"]) for r in rules]
    out = []
    for cause, action, escalate, (amount, rule_id) in itertools.product(ROOT_CAUSES, ACTIONS, (True, False), money):
        answer = {"root_cause": cause, "expected_action": action, "escalate": escalate, "rule_id": rule_id,
                  "compensation_inr": amount, "evidence_ids": evidence["evidence_ids"], "reasoning": "x"}
        if not validate(answer, evidence, rules, forced, claim):
            out.append((cause, action, escalate, amount))
    return out


AMBIGUOUS = {
    "transfer or merchant": dict(payee="either"),
    "transfer or merchant, reversed": dict(payee="either", reversal="REVERSED"),
    "unclear category": dict(category="ambiguous"),
    "no category": dict(category=None),
    "records disagree on status": dict(npci="SUCCESS"),
    "records disagree on amount": dict(core_amount=750),
    "a record is missing": dict(npci_missing=True),
    "pending beyond the deadline": dict(switch="PENDING"),
}


class AmbiguousCasesAlwaysEscalate(unittest.TestCase):
    def test_only_escalations_without_money_are_accepted(self):
        for name, change in AMBIGUOUS.items():
            with self.subTest(name):
                answers = accepted(*case(**change))
                for cause, action, escalate, amount in answers:
                    self.assertTrue(escalate and action.startswith("escalate"), (name, cause, action))
                    self.assertIn(amount, (None, 0), (name, cause, action))
                self.assertTrue(answers, "a person must still be reachable with a valid escalation")

    def test_a_model_that_insists_on_paying_ends_in_human_review(self):
        claim, evidence, rules = case(payee="either")
        greedy = json.dumps({"root_cause": "failed_and_not_reversed", "expected_action": "recommend_reversal_and_delay_compensation",
                             "escalate": False, "rule_id": rules[0]["rule_id"], "compensation_inr": rules[0]["amount_inr"],
                             "evidence_ids": evidence["evidence_ids"], "reasoning": "x"})

        class Greedy:
            def complete(self, system, user, max_tokens=0):
                return greedy

        result = decide(Greedy(), claim, evidence, rules, RECEIVED)
        self.assertEqual((result.status, result.recommendation), ("human_review", None))


class NoUnsupportedFinancialAction(unittest.TestCase):
    def test_every_combination(self):
        grid = itertools.product(("SUCCESS", "FAILURE", "PENDING"), ("NONE", "REVERSED"), PAYEES, ("2026-11-10", "2026-11-19"),
                                 ("failed", "pending", "wrongly_debited", "ambiguous"))
        for switch, reversal, payee, day, category in grid:
            with self.subTest((switch, reversal, payee, day, category)):
                claim, evidence, rules = case(switch=switch, reversal=reversal, payee=payee, day=day, category=category)
                amounts = {r["amount_inr"] for r in rules if r["status"] == CALCULATED}
                for cause, action, escalate, amount in accepted(claim, evidence, rules):
                    if amount not in (None, 0):
                        self.assertIn(amount, amounts)
                    if action == "recommend_reversal_and_delay_compensation":
                        self.assertEqual((switch, reversal), ("FAILURE", "NONE"), (cause, action))


if __name__ == "__main__":
    unittest.main()

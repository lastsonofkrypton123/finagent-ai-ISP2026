import json
import unittest

from resolveupi.agents.decision import build_facts, decide, problems_with
from resolveupi.llm import LLMError, MockLLM
from resolveupi.lookup import MockBanking
from resolveupi.mock_models import UNAUTH, ScriptedDecisionModel

BANK = MockBanking()
COMPLAINTS = {c["complaint_id"]: c for c in json.load(open("data/cases/complaints_dev.json", encoding="utf-8"))["complaints"]}
LABELS = json.load(open("eval_truth/labels_dev.json", encoding="utf-8"))["labels"]


def _case(case_id):
    label = next(l for l in LABELS if l["case_id"] == case_id)
    c = COMPLAINTS[label["complaint_id"]]
    # Stand-in for Intake's claimed category (Intake is not wired in yet)
    unauth = any(m in c["text"] for m in UNAUTH)
    category = "wrongly_debited" if unauth else {"failed": "failed", "pending": "pending"}.get(label["dispute_type"], "failed")
    return label, c, category


def _run(llm, case_id):
    label, c, category = _case(case_id)
    return decide(llm, label["txn_ref"], c["received_at"], category, BANK.all_systems(label["txn_ref"]))


def _facts(case_id):
    label, c, category = _case(case_id)
    return build_facts(label["txn_ref"], c["received_at"], category, BANK.all_systems(label["txn_ref"]))


class _Failing:
    is_mock = False

    def complete(self, *a, **k):
        raise LLMError("boom")


class _Sequence:
    """Replies in order, to test the retry."""
    is_mock = False

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def complete(self, system, user, max_tokens=0):
        self.seen.append(user)
        return self.replies.pop(0)


class FactsTests(unittest.TestCase):
    def test_missing_record_is_flagged_not_filled(self):
        f = _facts("DEV-001")  # UPI switch record missing
        self.assertEqual(f["checks"]["missing_systems"], ["upi_switch"])
        self.assertIsNone(f["lookups"]["upi_switch"]["record"])
        self.assertIsNone(f["rule_result"])
        self.assertEqual(len(f["allowed_evidence_ids"]), 2)

    def test_conflicts_are_flagged_and_no_rule_is_run(self):
        amount = next(l for l in LABELS if l["root_cause"] == "conflicting_records_amount")
        status = next(l for l in LABELS if l["root_cause"] == "conflicting_records_status")
        self.assertTrue(_facts(amount["case_id"])["checks"]["amount_conflict"])
        self.assertTrue(_facts(status["case_id"])["checks"]["status_conflict"])
        self.assertIsNone(_facts(amount["case_id"])["rule_result"])

    def test_rule_result_is_calculated_by_code_for_a_late_reversal(self):
        late = next(l for l in LABELS if l["root_cause"] == "failed_and_reversed_late")
        rule = _facts(late["case_id"])["rule_result"]
        self.assertEqual(rule["status"], "calculated")
        self.assertEqual(rule["amount_inr"], late["compensation_inr"])

    def test_facts_never_contain_complaint_text_or_labels(self):
        label, c, _ = _case("DEV-003")
        blob = json.dumps(_facts("DEV-003"), ensure_ascii=False)
        self.assertNotIn(c["text"][:20], blob)
        self.assertNotIn(label["root_cause"], blob)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        late = next(l for l in LABELS if l["root_cause"] == "failed_and_reversed_late")
        self.facts = _facts(late["case_id"])
        rule = self.facts["rule_result"]
        self.good = {"root_cause": "failed_and_reversed_late", "expected_action": "recommend_delay_compensation",
                     "escalate": False, "rule_id": rule["rule_id"], "compensation_inr": rule["amount_inr"],
                     "evidence_ids": self.facts["allowed_evidence_ids"], "reasoning": "Reversed after the deadline."}

    def test_good_answer_passes(self):
        self.assertEqual(problems_with(self.good, self.facts), [])

    def test_each_kind_of_bad_answer_is_caught(self):
        cases = {
            "root_cause": {"root_cause": "made_up"},
            "expected_action": {"expected_action": "refund_now"},
            "escalate": {"escalate": True},
            "reasoning": {"reasoning": " "},
            "evidence": {"evidence_ids": ["EV-FAKE-1"]},
            "amount": {"compensation_inr": self.good["compensation_inr"] + 100},
            "rule": {"rule_id": "RULE-NOPE"},
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertTrue(problems_with({**self.good, **change}, self.facts), name)

    def test_non_object_is_rejected(self):
        self.assertTrue(problems_with("text", self.facts))

    def test_missing_records_force_escalation_with_no_compensation(self):
        facts = _facts("DEV-001")
        answer = {"root_cause": "undetermined_missing_switch_record", "expected_action": "escalate_missing_evidence",
                  "escalate": True, "rule_id": None, "compensation_inr": None,
                  "evidence_ids": facts["allowed_evidence_ids"], "reasoning": "Switch record missing."}
        self.assertEqual(problems_with(answer, facts), [])
        bold = {**answer, "root_cause": "failed_and_not_reversed", "expected_action": "recommend_reversal_and_delay_compensation",
                "escalate": False}
        self.assertTrue(any("must escalate" in p for p in problems_with(bold, facts)))


class RootCauseCheckTests(unittest.TestCase):
    def _answer(self, facts, cause, action, escalate=False):
        rule = facts["rule_result"]
        return {"root_cause": cause, "expected_action": action, "escalate": escalate,
                "rule_id": rule and rule["rule_id"], "compensation_inr": rule and rule["amount_inr"],
                "evidence_ids": facts["allowed_evidence_ids"], "reasoning": "x"}

    def _label(self, cause):
        return next(l for l in LABELS if l["root_cause"] == cause)

    def test_claiming_a_reversal_the_core_record_does_not_show_is_rejected(self):
        # The live-run failure: "reversed late" when reversal_status is NONE (DEV-016 style)
        facts = _facts(self._label("failed_and_not_reversed")["case_id"])
        bad = self._answer(facts, "failed_and_reversed_late", "recommend_delay_compensation")
        self.assertTrue(any("shows reversal_status NONE" in p for p in problems_with(bad, facts)))
        good = self._answer(facts, "failed_and_not_reversed", "recommend_reversal_and_delay_compensation")
        self.assertEqual(problems_with(good, facts), [])

    def test_denying_a_reversal_that_happened_is_rejected(self):
        facts = _facts(self._label("failed_and_reversed_late")["case_id"])
        bad = self._answer(facts, "failed_and_not_reversed", "recommend_reversal_and_delay_compensation")
        self.assertTrue(any("was reversed" in p for p in problems_with(bad, facts)))

    def test_on_time_versus_late_must_match_the_rule_delay(self):
        facts = _facts(self._label("failed_and_reversed_late")["case_id"])
        bad = self._answer(facts, "failed_and_auto_reversed_on_time", "inform_customer_already_reversed")
        self.assertTrue(any("days of delay" in p for p in problems_with(bad, facts)))

    def test_status_must_match_the_switch_record(self):
        pending = self._label("transaction_pending")["case_id"]
        facts = _facts(pending)
        bad = self._answer(facts, "failed_and_not_reversed", "recommend_reversal_and_delay_compensation")
        self.assertTrue(any("needs switch status FAILURE" in p for p in problems_with(bad, facts)))
        ok = self._answer(facts, "transaction_pending", "wait_and_inform_customer")
        self.assertEqual(problems_with(ok, facts), [])

    def test_missing_and_conflict_causes_must_be_real(self):
        ok_facts = _facts(self._label("transaction_successful")["case_id"])
        for cause, action in (("undetermined_missing_npci_record", "escalate_missing_evidence"),
                              ("conflicting_records_amount", "escalate_conflicting_records"),
                              ("conflicting_records_status", "escalate_conflicting_records")):
            bad = self._answer(ok_facts, cause, action, True)
            bad["compensation_inr"] = None
            self.assertTrue(problems_with(bad, ok_facts), cause)
        missing = _facts("DEV-001")  # switch record missing, so claiming the NPCI one is missing is wrong
        wrong = self._answer(missing, "undetermined_missing_npci_record", "escalate_missing_evidence", True)
        self.assertTrue(any("npci_status record is present" in p for p in problems_with(wrong, missing)))

    def test_correct_answers_pass_on_every_dev_case(self):
        for label in LABELS:
            facts = _facts(label["case_id"])
            rec = json.loads(ScriptedDecisionModel().complete("", "x\n" + json.dumps(facts)))
            self.assertEqual(problems_with(rec, facts), [], label["case_id"])


class DecideTests(unittest.TestCase):
    def test_mock_model_matches_the_answer_key_on_all_dev_cases(self):
        # Plumbing check only: we wrote both the scripted model and the labels, and the held-out set is untouched.
        wrong = []
        for label in LABELS:
            r = _run(ScriptedDecisionModel(), label["case_id"])
            rec = r.recommendation or {}
            if r.status != "recommendation" or r.attempts != 1 or not r.is_mock or \
                    (rec["root_cause"], rec["expected_action"], rec["escalate"]) != \
                    (label["root_cause"], label["expected_action"], label["escalate"]):
                wrong.append(label["case_id"])
        self.assertEqual(wrong, [])

    def test_bad_answer_is_retried_once_with_the_reason_then_accepted(self):
        good = json.loads(ScriptedDecisionModel().complete("", "x\n" + json.dumps(_facts("DEV-001"))))
        llm = _Sequence("not json", json.dumps(good))
        label, c, cat = _case("DEV-001")
        r = decide(llm, label["txn_ref"], c["received_at"], cat, BANK.all_systems(label["txn_ref"]))
        self.assertEqual((r.status, r.attempts), ("recommendation", 2))
        self.assertIn("rejected", llm.seen[1])

    def test_two_bad_answers_go_to_human_review_and_keep_the_rejected_one(self):
        bad = json.dumps({"root_cause": "made_up"})
        r = _run(_Sequence(bad, bad), "DEV-001")
        self.assertEqual((r.status, r.attempts), ("human_review", 2))
        self.assertIsNone(r.recommendation)
        self.assertEqual(r.rejected_recommendation, {"root_cause": "made_up"})
        self.assertTrue(r.reasons)

    def test_model_error_goes_to_human_review(self):
        r = _run(_Failing(), "DEV-001")
        self.assertEqual(r.status, "human_review")
        self.assertIn("model call failed", r.reasons[0])

    def test_cannot_be_talked_into_paying_on_a_gap(self):
        # A model that ignores the missing record and recommends compensation is rejected twice.
        facts = _facts("DEV-001")
        greedy = json.dumps({"root_cause": "failed_and_not_reversed", "expected_action": "recommend_reversal_and_delay_compensation",
                             "escalate": False, "rule_id": None, "compensation_inr": 500,
                             "evidence_ids": facts["allowed_evidence_ids"], "reasoning": "pay"})
        r = _run(MockLLM(default=greedy), "DEV-001")
        self.assertEqual(r.status, "human_review")
        self.assertIsNone(r.recommendation)


if __name__ == "__main__":
    unittest.main()

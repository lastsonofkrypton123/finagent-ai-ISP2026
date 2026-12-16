import json, pathlib, unittest
from resolveupi import decision as d

FX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "decision_stub.json").read_text(encoding="utf-8"))

def run(name, model=d.mock_model):
    c = FX[name]
    return d.decide(c["case_card"], c["timeline"], c["rules"], model)

class DecisionTests(unittest.TestCase):
    def test_clean_case(self):
        p = run("clean")
        self.assertEqual((p["root_cause"], p["action"]), ("debited_not_credited", "check_with_beneficiary_bank"))
        self.assertEqual(p["escalation_reasons"], ["rule currency unverified (demonstration only)"])
        self.assertFalse(p["executes_actions"])

    def test_conflict_escalates_even_if_model_says_no(self):
        m = lambda *a: {**d.mock_model(*a), "escalate": False, "root_cause": "debited_not_credited",
                        "action": "check_with_beneficiary_bank"}
        p = run("conflict", m)
        self.assertTrue(p["escalate"])
        self.assertIn("conflicting records", p["escalation_reasons"])

    def test_missing_rule_and_records_escalate(self):
        p = run("missing_rule")
        self.assertTrue(p["escalate"])
        self.assertIn("rule missing or ambiguous", p["escalation_reasons"])

    def test_invented_evidence_id_rejected(self):
        m = lambda *a: {**d.mock_model(*a), "evidence_ids": ["FAKE-1"]}
        p = run("clean", m)
        self.assertEqual(p["action"], "manual_investigation")
        self.assertTrue(p["escalate"])

    def test_financial_action_rejected(self):
        m = lambda *a: {**d.mock_model(*a), "reasoning": "Refund the customer now"}
        self.assertEqual(run("clean", m)["action"], "manual_investigation")

    def test_unknown_action_rejected(self):
        m = lambda *a: {**d.mock_model(*a), "action": "reverse_transaction"}
        self.assertEqual(run("clean", m)["action"], "manual_investigation")

    def test_model_crash_becomes_manual_case(self):
        def boom(*a): raise TimeoutError
        p = run("clean", boom)
        self.assertTrue(p["escalate"])
        self.assertIn("TimeoutError", p["uncertainty"])

    def test_deadline_comes_from_rules_not_model(self):
        m = lambda *a: {**d.mock_model(*a), "deadline": "1999-01-01", "compensation_inr": 99999}
        p = run("clean", m)
        self.assertEqual(p["regulatory"]["deadline"], "2026-12-02")
        self.assertEqual(p["regulatory"]["compensation_inr"], 0)

if __name__ == "__main__":
    unittest.main()

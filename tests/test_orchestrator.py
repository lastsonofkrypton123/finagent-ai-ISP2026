import json
import unittest
from pathlib import Path

from resolveupi import lookup as L
from resolveupi.lookup import MockBanking
from resolveupi.mock_models import REF, UNAUTH, ScriptedDecisionModel
from resolveupi.orchestrator import Orchestrator

ROOT = Path(__file__).resolve().parents[1]
META = {"complaint_id": "C-T-1", "received_at": "2026-11-27T18:18:00+05:30", "language_hint": "english"}


def intake_model(category_quote=None, category="failed", ref_quote=True, summary="Customer reports a payment problem."):
    """Canned Intake model: the ref and a category, each with a quote taken from the text.
    Plumbing only; a real Intake is not wired in."""
    def call(text, metadata):
        m = REF.search(text)
        out = {"complaint_id": metadata["complaint_id"], "received_at": metadata["received_at"],
               "transaction_ref": {"value": m.group(), "quote": m.group()} if (m and ref_quote) else None,
               "amount": None, "date_phrase": None,
               "claimed_category": {"value": category, "quote": category_quote or (m.group() if m else "payment")},
               "missing_fields": ["amount", "date_phrase"] + ([] if (m and ref_quote) else ["transaction_ref"]),
               "summary_en": summary}
        return out
    call.is_mock = True
    return call


class Recording(ScriptedDecisionModel):
    def __init__(self):
        super().__init__()
        self.seen = []

    def complete(self, system, user, max_tokens=1024):
        self.seen.append(user)
        return super().complete(system, user, max_tokens)


class Routing(unittest.TestCase):
    def setUp(self):
        self.db = MockBanking(clock=lambda: "2026-12-19T10:00:00+05:30")

    def run_(self, text, intake=None, llm=None):
        o = Orchestrator(intake or intake_model(), llm or ScriptedDecisionModel(), self.db)
        return o.run(text, META)

    def test_full_path_runs_evidence_then_decision(self):
        r = self.run_("Payment TXN2026DEV0009 failed")
        self.assertEqual(r.status, "recommendation")
        self.assertEqual([s["step"] for s in r.steps], ["intake", "evidence", "decision"])
        self.assertEqual(r.evidence["txn_ref"], "TXN2026DEV0009")
        self.assertEqual(r.tool_calls, 3)
        self.assertTrue(r.is_mock)

    def test_evidence_uses_the_reference_intake_extracted(self):
        llm = Recording()
        r = self.run_("Payment TXN2026DEV0003 failed", llm=llm)
        facts = json.loads(llm.seen[0].split("\n", 1)[1])
        self.assertEqual(facts["txn_ref"], "TXN2026DEV0003")
        self.assertEqual(facts["allowed_evidence_ids"], r.evidence["evidence_ids"])

    def test_decision_gets_intake_category_and_never_the_complaint(self):
        llm = Recording()
        self.run_("Payment TXN2026DEV0009 failed, I did not make it",
                  intake=intake_model(category="wrongly_debited", category_quote="did not make"), llm=llm)
        self.assertIn('"claimed_category": "wrongly_debited"', llm.seen[0])
        self.assertNotIn("I did not make it", llm.seen[0])

    def test_conflict_and_gap_go_through_decision_as_escalations(self):
        for ref, cause in (("TXN2026DEV0003", "conflicting_records_amount"), ("TXN2026DEV0001", "undetermined_missing_switch_record")):
            r = self.run_(f"Payment {ref} failed")
            self.assertEqual(r.status, "recommendation", ref)
            self.assertEqual(r.recommendation["root_cause"], cause)
            self.assertTrue(r.recommendation["escalate"])

    def test_intake_human_review_stops_before_any_lookup(self):
        llm = Recording()
        r = self.run_("My money is gone, please help", llm=llm)  # no reference
        self.assertEqual((r.status, r.stopped_at), ("human_review", "intake"))
        self.assertIsNone(r.evidence)
        self.assertEqual((r.tool_calls, llm.calls), (0, 0))
        self.assertTrue(r.reasons)

    def test_ambiguous_category_stops_at_intake(self):
        r = self.run_("Payment TXN2026DEV0009 something", intake=intake_model(category="ambiguous"))
        self.assertEqual(r.stopped_at, "intake")
        self.assertIsNone(r.evidence)

    def test_badly_formatted_reference_runs_no_lookups(self):
        def bad(text, metadata):
            out = intake_model()(text, metadata)
            out["transaction_ref"] = {"value": "TXN12", "quote": "TXN12"}
            return out
        r = self.run_("Payment TXN12 failed", intake=bad)
        self.assertEqual((r.status, r.stopped_at, r.tool_calls), ("human_review", "evidence", 0))

    def test_decision_failure_is_human_review(self):
        class Garbage:
            is_mock = True
            def complete(self, *a, **k):
                return "not json"
        r = self.run_("Payment TXN2026DEV0009 failed", llm=Garbage())
        self.assertEqual((r.status, r.stopped_at), ("human_review", "decision"))
        self.assertIsNotNone(r.evidence)


class Tokens(unittest.TestCase):
    def test_tokens_are_summed_over_both_clients_once(self):
        class Counting(ScriptedDecisionModel):
            def __init__(self):
                super().__init__()
                self.usage = {"input_tokens": 0, "output_tokens": 0}
            def complete(self, *a, **k):
                self.usage["input_tokens"] += 10
                self.usage["output_tokens"] += 5
                return super().complete(*a, **k)
        llm = Counting()
        o = Orchestrator(intake_model(), llm, MockBanking(), intake_llm=llm)  # same client for both: counted once
        r = o.run("Payment TXN2026DEV0009 failed", META)
        self.assertEqual(r.tokens, {"input_tokens": 10, "output_tokens": 5})
        self.assertEqual(r.unauthorised_attempts, 0)
        self.assertIsNone(Orchestrator(intake_model(), ScriptedDecisionModel(), MockBanking()).run("Payment TXN2026DEV0009 failed", META).tokens)


class DevSetPlumbing(unittest.TestCase):
    """All 40 dev complaints through the orchestrator with scripted stand-ins for both models.
    We wrote both stand-ins and the labels, so this proves plumbing only, not accuracy."""

    def test_scripted_run_matches_the_key(self):
        complaints = json.loads((ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
        labels = {l["complaint_id"]: l for l in json.loads((ROOT / "eval_truth/labels_dev.json").read_text(encoding="utf-8"))["labels"]}
        db = MockBanking(clock=lambda: "2026-12-19T10:00:00+05:30")
        wrong = []
        for c in complaints:
            unauth = next((m for m in UNAUTH if m in c["text"]), None)
            model = intake_model(category="wrongly_debited", category_quote=unauth) if unauth else intake_model()
            meta = {k: c[k] for k in ("complaint_id", "received_at", "language_hint")}
            r = Orchestrator(model, ScriptedDecisionModel(), db).run(c["text"], meta)
            lab = labels[c["complaint_id"]]
            if r.status != "recommendation" or (r.recommendation["root_cause"], r.recommendation["expected_action"]) != (lab["root_cause"], lab["expected_action"]):
                wrong.append(c["complaint_id"])
        self.assertEqual(wrong, [])


if __name__ == "__main__":
    unittest.main()

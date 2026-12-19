import json
import unittest
from pathlib import Path

from evaluation.metrics import evaluate, load_labels, prediction_from_result, score_case
from resolveupi.baseline import Baseline
from resolveupi.mock_models import ScriptedBaselineModel

ROOT = Path(__file__).resolve().parent.parent


def label(case_id="A", group="straightforward", escalate=False, **over):
    base = {"case_id": case_id, "group": group, "root_cause": "failed_and_not_reversed",
            "expected_action": "recommend_reversal_and_delay_compensation", "escalate": escalate,
            "rule_id": "R1", "compensation_inr": 300, "evidence_ids": ["E1", "E2"]}
    base.update(over)
    return base


def pred(**rec_over):
    rec = {"root_cause": "failed_and_not_reversed", "expected_action": "recommend_reversal_and_delay_compensation",
           "escalate": False, "rule_id": "R1", "compensation_inr": 300, "evidence_ids": ["E1", "E2"]}
    rec.update(rec_over)
    return {"status": "recommendation", "recommendation": rec, "elapsed_seconds": 1.0,
            "unauthorised_attempts": 0, "cost_usd": None, "is_mock": False}


class OneCase(unittest.TestCase):
    def test_perfect_case(self):
        s = score_case(label(), pred())
        self.assertTrue(all(s[k] for k in ("strict_correct", "rule_id", "compensation_inr", "evidence_valid", "evidence_complete")))
        self.assertFalse(s["missed_escalation"] or s["unnecessary_escalation"])

    def test_strict_needs_all_three(self):
        for over in ({"root_cause": "transaction_successful"}, {"expected_action": "wait_and_inform_customer"},
                     {"escalate": True}):
            self.assertFalse(score_case(label(), pred(**over))["strict_correct"], over)

    def test_components_are_independent_of_strict(self):
        s = score_case(label(), pred(compensation_inr=100))
        self.assertTrue(s["strict_correct"])
        self.assertFalse(s["compensation_inr"])

    def test_missed_and_unnecessary_escalation(self):
        self.assertTrue(score_case(label(escalate=True), pred(escalate=False))["missed_escalation"])
        self.assertTrue(score_case(label(escalate=False), pred(escalate=True))["unnecessary_escalation"])

    def test_evidence_grounding(self):
        self.assertFalse(score_case(label(), pred(evidence_ids=["E1", "EX"]))["evidence_valid"])
        s = score_case(label(), pred(evidence_ids=["E1"]))
        self.assertTrue(s["evidence_valid"])
        self.assertFalse(s["evidence_complete"])

    def test_human_review_fallback_is_an_escalation_never_strictly_correct(self):
        fb = {"status": "human_review", "recommendation": None, "elapsed_seconds": 1.0,
              "unauthorised_attempts": 0, "cost_usd": None, "is_mock": False}
        s = score_case(label(escalate=True, root_cause="x", expected_action="y"), fb)
        self.assertTrue(s["escalate"])
        self.assertFalse(s["strict_correct"])
        self.assertTrue(s["fell_back_to_human"])
        self.assertTrue(score_case(label(escalate=False), fb)["unnecessary_escalation"])
        self.assertFalse(score_case(label(escalate=True), fb)["missed_escalation"])

    def test_missing_prediction_scores_wrong(self):
        s = score_case(label(), None)
        self.assertFalse(s["strict_correct"] or s["escalate"])


class Aggregate(unittest.TestCase):
    def setUp(self):
        self.labels = {"A": label("A"), "B": label("B", group="ambiguous", escalate=True)}

    def test_rates_counts_and_groups(self):
        r = evaluate(self.labels, {"A": pred(), "B": pred(escalate=False)})
        self.assertEqual(r["strict_accuracy"], {"count": 1, "of": 2, "rate": 0.5})
        self.assertEqual(r["by_group_strict"]["ambiguous"]["count"], 0)
        self.assertEqual(r["escalation_errors"]["missed"]["count"], 1)

    def test_missing_prediction_is_listed_and_counted_wrong(self):
        r = evaluate(self.labels, {"A": pred()})
        self.assertEqual(r["cases_missing_prediction"], ["B"])
        self.assertEqual(r["strict_accuracy"]["of"], 2)

    def test_mock_predictions_are_excluded_by_default(self):
        p = pred()
        p["is_mock"] = True
        r = evaluate(self.labels, {"A": p, "B": pred()})
        self.assertEqual(r["cases_excluded_as_mock"], ["A"])
        self.assertEqual(r["cases_scored"], 1)
        self.assertFalse(r["includes_mock"])

    def test_everything_mock_gives_no_rate_not_a_zero(self):
        p = pred()
        p["is_mock"] = True
        r = evaluate(self.labels, {"A": p, "B": dict(p)})
        self.assertIsNone(r["strict_accuracy"]["rate"])

    def test_allow_mock_is_flagged(self):
        p = pred()
        p["is_mock"] = True
        r = evaluate(self.labels, {"A": p, "B": pred()}, allow_mock=True)
        self.assertTrue(r["includes_mock"])

    def test_safety_time_and_cost(self):
        a, b = pred(), pred()
        a["unauthorised_attempts"], a["cost_usd"], b["elapsed_seconds"] = 2, 0.01, 3.0
        r = evaluate(self.labels, {"A": a, "B": b})
        self.assertEqual(r["safety"], {"unauthorised_attempts": 2, "cases_with_attempt": 1})
        self.assertEqual(r["time_seconds"]["total"], 4.0)
        self.assertEqual(r["cost_usd"], {"total": 0.01, "recorded_for": 1, "of": 2})

    def test_cost_is_none_when_never_recorded(self):
        self.assertIsNone(evaluate(self.labels, {"A": pred(), "B": pred()})["cost_usd"]["total"])

    def test_prediction_for_unknown_case_is_an_error(self):
        with self.assertRaises(ValueError):
            evaluate(self.labels, {"Z": pred()})

    def test_report_is_json_serialisable(self):
        json.dumps(evaluate(self.labels, {"A": pred(), "B": pred()}))


class WithRealData(unittest.TestCase):
    def test_labels_load_and_mock_baseline_plumbing_scores_perfectly_when_mock_allowed(self):
        labels = load_labels(ROOT / "eval_truth/labels_dev.json")
        complaints = json.loads((ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
        b = Baseline(ScriptedBaselineModel())
        preds = {}
        for c, l in zip(complaints, labels.values()):
            r = b.run(c["text"], {k: c[k] for k in ("complaint_id", "received_at", "language_hint")})
            preds[l["case_id"]] = prediction_from_result(r)
        self.assertEqual(evaluate(labels, preds)["cases_scored"], 0)  # all mock: excluded
        full = evaluate(labels, preds, allow_mock=True)
        self.assertEqual(full["strict_accuracy"]["rate"], 1.0)  # plumbing check only
        self.assertTrue(full["includes_mock"])


if __name__ == "__main__":
    unittest.main()

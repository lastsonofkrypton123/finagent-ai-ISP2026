import io
import json
import tempfile
import unittest
from pathlib import Path

from evaluation import run_eval as RE
from resolveupi.baseline import Baseline
from resolveupi.config import Config
from resolveupi.llm import ClaudeLLM

MOCK = Config(mock_llm=True)


class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dev_mock_run_writes_a_file_and_excludes_mock_from_metrics(self):
        path, report = RE.run("dev", "baseline", MOCK, self.out)
        self.assertTrue(path.exists())
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["meta"]["case_set"], "dev")
        m = report["metrics"]
        self.assertEqual((m["cases_scored"], len(m["cases_excluded_as_mock"])), (0, 40))
        self.assertIsNone(m["strict_accuracy"]["rate"])
        self.assertTrue(report["meta"]["mock_mode"])

    def test_allow_mock_gives_a_flagged_plumbing_score(self):
        _, report = RE.run("dev", "baseline", MOCK, self.out, allow_mock=True)
        self.assertTrue(report["metrics"]["includes_mock"])
        self.assertEqual(report["metrics"]["strict_accuracy"]["of"], 40)
        self.assertEqual(report["metrics"]["strict_accuracy"]["rate"], 1.0)  # plumbing only

    def test_limit_runs_a_prefix_of_the_dev_set(self):
        _, report = RE.run("dev", "baseline", MOCK, self.out, allow_mock=True, limit=5)
        self.assertEqual(report["metrics"]["cases_scored"], 5)
        self.assertEqual(len(report["cases"]), 5)

    def test_report_holds_the_audit_steps(self):
        _, report = RE.run("dev", "baseline", MOCK, self.out, limit=1)
        case = next(iter(report["cases"].values()))
        self.assertGreaterEqual(len(case["steps"]), 3)


class DecisionPipelineRuns(unittest.TestCase):
    def test_dev_run_plumbing_score_and_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, report = RE.run("dev", "decision_pipeline", MOCK, Path(tmp), allow_mock=True)
        self.assertEqual(report["metrics"]["strict_accuracy"], {"count": 40, "of": 40, "rate": 1.0})  # plumbing only
        self.assertIn("stand-in", report["meta"]["note"])
        self.assertEqual(report["meta"]["architecture"], "decision_pipeline")

    def test_mock_is_excluded_by_default_and_held_out_guard_applies(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, report = RE.run("dev", "decision_pipeline", MOCK, Path(tmp), limit=3)
            self.assertEqual(report["metrics"]["cases_scored"], 0)
            with self.assertRaises(SystemExit):
                RE.run("eval", "decision_pipeline", MOCK, Path(tmp))

    def test_no_reference_goes_to_human_review_and_live_needs_key(self):
        from resolveupi.pipeline import DecisionPipeline
        r = DecisionPipeline(RE.ScriptedDecisionModel()).run(
            "my money is gone", {"complaint_id": "C-X", "received_at": "2026-11-20T10:00:00+05:30", "language_hint": "en"})
        self.assertEqual(r.status, "human_review")
        with self.assertRaises(SystemExit):
            RE.make_decision_pipeline(Config(mock_llm=False, api_key=None))


class MultiAgentRuns(unittest.TestCase):
    def test_dev_run_plumbing_score_and_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, report = RE.run("dev", "multi_agent", MOCK, Path(tmp), allow_mock=True)
        self.assertEqual(report["metrics"]["strict_accuracy"], {"count": 40, "of": 40, "rate": 1.0})  # plumbing only
        self.assertIn("orchestrator", report["meta"]["note"])
        self.assertEqual(report["meta"]["architecture"], "multi_agent")
        self.assertEqual(report["metrics"]["escalation_errors"]["fell_back_to_human"]["count"], 0)

    def test_mock_excluded_by_default_and_held_out_guard_applies(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, report = RE.run("dev", "multi_agent", MOCK, Path(tmp), limit=3)
            self.assertEqual(report["metrics"]["cases_scored"], 0)
            with self.assertRaises(SystemExit):
                RE.run("eval", "multi_agent", MOCK, Path(tmp))

    def test_records_show_each_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, report = RE.run("dev", "multi_agent", MOCK, Path(tmp), limit=2, allow_mock=True)
        steps = [s["step"] for s in report["cases"]["DEV-001"]["steps"]]
        self.assertEqual(steps, ["intake", "evidence", "decision"])
        self.assertEqual(report["cases"]["DEV-001"]["tool_calls"], 3)

    def test_live_claude_needs_key_and_sarvam_http_needs_none(self):
        with self.assertRaises(SystemExit):
            RE.make_multi_agent(Config(mock_llm=False, api_key=None))
        system = RE.make_multi_agent(Config(mock_llm=False, provider="sarvam_http"))  # key optional: a proxy adds it
        self.assertFalse(system.decision_llm.is_mock)


class HeldOutGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_eval_needs_final_flag(self):
        with self.assertRaises(SystemExit):
            RE.run("eval", "baseline", MOCK, self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_eval_cannot_be_limited(self):
        with self.assertRaises(SystemExit):
            RE.run("eval", "baseline", MOCK, self.out, final=True, limit=3)

    def test_eval_runs_once_per_architecture(self):
        path, report = RE.run("eval", "baseline", MOCK, self.out, final=True)
        self.assertTrue(path.name.startswith("final_eval_baseline_"))
        self.assertEqual(len(report["cases"]), 20)
        with self.assertRaises(SystemExit):
            RE.run("eval", "baseline", MOCK, self.out, final=True)

    def test_dev_runs_are_not_limited_to_once(self):
        RE.run("dev", "baseline", MOCK, self.out, limit=1)
        RE.run("dev", "baseline", MOCK, self.out, limit=1)


class Isolation(unittest.TestCase):
    def test_system_under_test_sees_only_complaint_text_and_metadata(self):
        seen = []

        class Spy:
            def run(self, text, meta):
                seen.append((text, meta))
                return Baseline(RE.ScriptedBaselineModel()).run(text, meta)

        RE.run_cases(Spy(), json.loads((RE.ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"][:3])
        for text, meta in seen:
            self.assertEqual(set(meta), {"complaint_id", "received_at", "language_hint"})
            self.assertNotIn("root_cause", text)

    def test_unknown_set_and_missing_key_in_live_mode(self):
        with self.assertRaises(SystemExit):
            RE.run("nope", "baseline", MOCK, tempfile.gettempdir())
        with self.assertRaises(SystemExit):
            RE.make_baseline(Config(mock_llm=False, api_key=None))


class Cost(unittest.TestCase):
    def test_cost_from_tokens_and_user_given_prices(self):
        self.assertAlmostEqual(RE.cost_usd({"input_tokens": 2000, "output_tokens": 500}, 1.0, 5.0), 0.0045)
        self.assertIsNone(RE.cost_usd({"input_tokens": 1}, None, None))
        self.assertIsNone(RE.cost_usd(None, 1.0, 5.0))

    def test_client_counts_tokens_and_baseline_reports_them_per_case(self):
        replies = iter([
            {"final": {"root_cause": "transaction_successful", "expected_action": "explain_to_customer_no_refund",
                       "escalate": False, "rule_id": None, "compensation_inr": 0, "evidence_ids": [],
                       "customer_reply_draft": "ok"}},
        ])

        def transport(req):
            return json.dumps({"content": [{"type": "text", "text": json.dumps(next(replies))}],
                               "usage": {"input_tokens": 120, "output_tokens": 40}}).encode()

        llm = ClaudeLLM("sk-test", "m", transport)
        meta = {"complaint_id": "C-X", "received_at": "2026-11-20T10:00:00+05:30", "language_hint": "en"}
        r = Baseline(llm).run("Reference TXN2026DEV0001", meta)
        self.assertEqual(r.tokens, {"input_tokens": 120, "output_tokens": 40})
        self.assertEqual(llm.usage["input_tokens"], 120)

    def test_mock_runs_record_no_tokens(self):
        r = Baseline(RE.ScriptedBaselineModel()).run(
            "Reference TXN2026DEV0001",
            {"complaint_id": "C-X", "received_at": "2026-11-20T10:00:00+05:30", "language_hint": "en"})
        self.assertIsNone(r.tokens)


if __name__ == "__main__":
    unittest.main()

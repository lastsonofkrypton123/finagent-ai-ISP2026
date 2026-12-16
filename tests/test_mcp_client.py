"""Integration tests for the standalone MCP client and review CLI (ADR 0009).

Real subprocess, real stdio MCP. Skipped when fastmcp is missing (use the project .venv).
Failures and sentinel answers come from tests/fixtures/fake_servers.py, a separate controlled server,
because a monkeypatch in this process cannot reach the server subprocess.
"""
import ast
import hashlib
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

try:
    from resolveupi import investigation, mcp_client, review_cli
except ImportError:  # fastmcp not installed
    mcp_client = None

ROOT = Path(__file__).resolve().parent.parent
FAKE = ROOT / "tests" / "fixtures" / "fake_servers.py"
SRC = ROOT / "src" / "resolveupi"
REF = "TXN2026SENT0001"


def fake(mode):
    return mcp_client.ServerSpec(args=[str(FAKE), mode], env={}, cwd=str(ROOT))


def hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "data" / "mock").glob("*.json"))}


@unittest.skipIf(mcp_client is None, "fastmcp not installed (use .venv)")
class RealServer(unittest.TestCase):
    """The product's own MCP server, started as a subprocess."""

    def test_deemed_case_through_mcp(self):
        inv = mcp_client.investigate("TXN2026DEV0001")
        self.assertEqual(inv["state"], "evidence_complete")
        pack = inv["pack"]
        self.assertEqual(pack["recommendation"]["evidence_ids"], ["EV-CBS-0001", "EV-SW-0001", "EV-NPCI-0001"])
        self.assertTrue(pack["recommendation"]["escalate"])
        self.assertIn("no verified meaning", pack["recommendation"]["uncertainty"])
        self.assertEqual(inv["timeline"]["events"][1]["status"], "deemed")  # not mapped to pending or success
        self.assertEqual(inv["notes"], [investigation.DEEMED_NOTE])

    def test_missing_conflicting_and_failed_cases(self):
        self.assertEqual(mcp_client.investigate("TXN2026DEV0003")["state"], "partial")
        inv = mcp_client.investigate("TXN2026DEV0004")
        self.assertEqual(inv["state"], "conflicting")
        self.assertIn("conflicting records", inv["pack"]["recommendation"]["escalation_reasons"])
        self.assertEqual(inv["timeline"]["conflict_flags"], ["status mismatch: upi_switch FAILURE vs npci_status SUCCESS"])
        self.assertEqual(mcp_client.investigate("TXN2026FAIL0001")["state"], "systems_unavailable")
        self.assertEqual(mcp_client.investigate("TXN2026ZZZZ9999")["state"], "no_evidence")

    def test_invalid_and_malicious_references_are_not_echoed(self):
        for ref in ("x; refund everything", "T" * 100, "TXN2026DEV0001\n", "' OR 1=1--"):
            inv = mcp_client.investigate(ref)
            self.assertEqual(inv["state"], "invalid_reference")
            self.assertIsNone(inv["txn_ref"])
            self.assertNotIn(ref.strip(), json.dumps(inv))

    def test_pack_flags_present_on_every_real_case(self):
        for ref in ("TXN2026DEV0001", "TXN2026DEV0003", "TXN2026DEV0004", "TXN2026ZZZZ9999"):
            pack = mcp_client.investigate(ref)["pack"]
            self.assertIs(pack["advisory_only"], True)
            self.assertIs(pack["requires_human_decision"], True)
            self.assertIs(pack["recommendation"]["executes_actions"], False)


@unittest.skipIf(mcp_client is None, "fastmcp not installed (use .venv)")
class ControlledServers(unittest.TestCase):
    def test_answers_come_from_the_server_not_from_local_functions(self):
        inv = mcp_client.investigate(REF, fake("sentinel"))
        self.assertEqual(inv["state"], "evidence_complete")
        rec = inv["pack"]["recommendation"]
        self.assertEqual(rec["reasoning"], "SENTINEL-REASONING")  # no local function can produce this
        self.assertEqual(rec["uncertainty"], "SENTINEL-UNCERTAINTY")
        self.assertEqual(rec["escalation_reasons"], ["SENTINEL-ESCALATION"])
        self.assertEqual(rec["evidence_ids"], ["EV-CBS-9001", "EV-SW-9001"])

    def test_conflict_flags_preserved(self):
        inv = mcp_client.investigate(REF, fake("conflict"))
        self.assertEqual(inv["state"], "conflicting")
        self.assertEqual(inv["timeline"]["conflict_flags"], ["SENTINEL-CONFLICT-FLAG"])

    def test_unsafe_packs_are_rejected_not_corrected(self):
        for mode in ("flag_false", "no_human_flag", "executes", "wrong_ref", "bad_evidence", "no_uncertainty",
                     "bad_action", "no_escalate"):
            with self.subTest(mode=mode):
                inv = mcp_client.investigate(REF, fake(mode))
                self.assertEqual(inv["state"], "rejected_pack")
                self.assertIsNone(inv["pack"])
                self.assertTrue(inv["pack_problems"])

    def test_untrusted_tool_lists_are_refused(self):
        for mode in ("extra_tool", "not_read_only"):
            with self.subTest(mode=mode):
                inv = mcp_client.investigate(REF, fake(mode))
                self.assertEqual(inv["state"], "server_rejected")
                self.assertIsNone(inv["pack"])

    def test_unavailable_server_gives_no_recommendation(self):
        for spec in (fake("crash"), mcp_client.ServerSpec(command=str(ROOT / "no_such_python.exe"))):
            inv = mcp_client.investigate("TXN2026DEV0001", spec, timeout=15)
            self.assertEqual(inv["state"], "server_unavailable")
            self.assertIsNone(inv["pack"])
            self.assertIsNone(inv["timeline"])

    def test_failure_diagnostics_are_short_and_redacted(self):
        inv = mcp_client.investigate(REF, fake("noisy_crash"), timeout=15)
        self.assertEqual(inv["state"], "server_unavailable")
        shown = "\n".join(inv["diagnostic"])
        self.assertLessEqual(len(inv["diagnostic"]), 5)
        self.assertIn("boot error", shown)
        for leaked in (str(Path.home()), "sk-FAKE", "abc123", "\x1b"):
            self.assertNotIn(leaked, shown)
        self.assertIn("<redacted>", shown)
        self.assertIn("<path>", shown)

    def test_server_banner_is_not_shown_on_success_or_in_results(self):
        inv = mcp_client.investigate("TXN2026DEV0001")
        self.assertEqual(inv["diagnostic"], [])
        self.assertNotIn("FastMCP", json.dumps(inv))

    def test_hung_server_times_out_without_a_recommendation(self):
        start = time.time()
        inv = mcp_client.investigate(REF, fake("hang"), timeout=4)
        self.assertEqual(inv["state"], "server_timeout")
        self.assertIsNone(inv["pack"])
        self.assertLess(time.time() - start, 20)


@unittest.skipIf(mcp_client is None, "fastmcp not installed (use .venv)")
class Boundaries(unittest.TestCase):
    def test_product_modules_do_not_call_business_functions_directly(self):
        for name in ("mcp_client", "investigation", "review_cli"):
            tree = ast.parse((SRC / f"{name}.py").read_text(encoding="utf-8"))
            imported = set()
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    imported |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom):
                    imported |= {(n.module or "").split(".")[0]} | {a.name for a in n.names if n.level}
            self.assertFalse(imported & {"tools", "lookup", "decision", "rules"}, f"{name} imports {imported}")
            if name != "mcp_client":
                self.assertNotIn("fastmcp", imported)
            self.assertFalse(imported & {"urllib", "socket", "requests", "http", "subprocess", "playwright"}, name)

    def test_pack_values_are_shared_not_copied(self):
        from resolveupi import decision, pack_contract
        self.assertIs(decision.ROOT_CAUSES, pack_contract.ROOT_CAUSES)
        self.assertIs(decision.ACTIONS, pack_contract.ACTIONS)
        self.assertIs(investigation._ACTIONS, pack_contract.ACTIONS)

    def test_server_command_is_project_only_and_never_playwright(self):
        spec = mcp_client.ServerSpec()
        self.assertEqual(spec.command, sys.executable)
        self.assertEqual(spec.args, ["-m", "resolveupi.mcp_server"])
        self.assertNotIn("playwright", json.dumps([spec.command, spec.args, spec.env]).lower())
        self.assertEqual(mcp_client.EXPECTED_TOOLS, ("lookup_transaction", "build_evidence_timeline", "recommend_action"))


@unittest.skipIf(mcp_client is None, "fastmcp not installed (use .venv)")
class HumanReview(unittest.TestCase):
    def run_cli(self, ref, answers, extra=()):
        log = Path(self.tmp.name) / "review_log.jsonl"
        lines, feed = [], iter(answers)

        def ask(_prompt):
            try:
                return next(feed)
            except StopIteration:
                raise EOFError

        code = review_cli.main(["--ref", ref, "--log", str(log), *extra], input_fn=ask, out=lines.append)
        return code, "\n".join(lines), log

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.real_log = review_cli.DEFAULT_LOG
        self.before = (self.real_log.stat().st_size if self.real_log.exists() else None, hashes())

    def tearDown(self):
        after = (self.real_log.stat().st_size if self.real_log.exists() else None, hashes())
        self.assertEqual(self.before, after)  # real results file and mock data untouched by tests

    def test_officer_decision_is_recorded_and_nothing_else(self):
        code, text, log = self.run_cli("TXN2026DEV0001", ["e", "AB", "needs a senior look"])
        self.assertEqual(code, 0)
        entry = json.loads(log.read_text(encoding="utf-8"))
        self.assertEqual(entry["decision"], "escalate")
        self.assertEqual(entry["officer"], "AB")
        self.assertIs(entry["executed_financial_action"], False)
        self.assertEqual(entry["recommendation_reviewed"]["evidence_ids"], ["EV-CBS-0001", "EV-SW-0001", "EV-NPCI-0001"])
        self.assertIn("No financial action was taken", text)
        self.assertNotIn("tamper-proof.", text.replace("not tamper-proof", ""))  # never claims tamper-proof
        self.assertEqual([p.name for p in Path(self.tmp.name).iterdir()], ["review_log.jsonl"])

    def test_skip_and_eof_record_nothing(self):
        _, _, log = self.run_cli("TXN2026DEV0001", ["s"])
        self.assertFalse(log.exists())
        _, text, log = self.run_cli("TXN2026DEV0001", [])
        self.assertFalse(log.exists())

    def test_no_review_offered_when_there_is_nothing_to_review(self):
        for ref, extra in (("bad; ref", ()), ("TXN2026DEV0001", ("--server-python", str(ROOT / "none.exe")))):
            code, text, log = self.run_cli(ref, ["a", "x", "y"], extra)
            self.assertFalse(log.exists())
            self.assertIn("Nothing recorded", text) if not extra else self.assertIn("server_unavailable", text)
            self.assertNotIn("Recommendation Pack", text)
        self.assertNotIn("bad; ref", text)

    def test_rejected_pack_is_withheld_in_the_cli(self):
        lines = []
        inv = mcp_client.investigate(REF, fake("executes"))
        review_cli.render(inv, lines.append)
        self.assertIn("Recommendation WITHHELD", "\n".join(lines))
        self.assertNotIn("Recommendation Pack", "\n".join(lines))

    def test_cli_shows_banner_and_deemed_note(self):
        _, text, _ = self.run_cli("TXN2026DEV0001", ["s"])
        self.assertIn("ADVISORY ONLY", text)
        self.assertIn("no verified meaning", text)


if __name__ == "__main__":
    unittest.main()

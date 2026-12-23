"""The simulated bank API (bank_api/) and its client, over real HTTP on 127.0.0.1. Faults come from a second local server."""
import importlib.util
import json
import os
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from resolveupi import apilog  # noqa: E402
from resolveupi.agents.decision import must_escalate  # noqa: E402
from resolveupi.bank_client import HttpBanking, make_banking  # noqa: E402
from resolveupi.evidence import gather_evidence  # noqa: E402
from resolveupi.llm import SarvamHTTP  # noqa: E402
from resolveupi.lookup import MockBanking  # noqa: E402
from resolveupi.mock_models import ScriptedDecisionModel, ScriptedIntakeModel, ScriptedReplyModel  # noqa: E402
from resolveupi.orchestrator import Pipeline  # noqa: E402
from resolveupi.store import RunStore  # noqa: E402
from tests.test_store import FakeConn  # noqa: E402
from tools.build_bank_snapshot import TARGET, snapshot  # noqa: E402

KEY = "test-only-key-0123456789abcdef"
spec = importlib.util.spec_from_file_location("bank_service", ROOT / "bank_api" / "api" / "index.py")
service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(service)


def start(test_case, handler):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test_case.addClassCleanup(server.server_close)
    test_case.addClassCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_address[1]}"


class Faulty(BaseHTTPRequestHandler):
    """Answers every request the way `Faulty.mode` says."""
    mode = "500"
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Faulty.seen.append(self.path)
        good = dict(MockBanking().lookup("core_banking", "TXN2026DEV0007").record)
        status, body = {
            "500": (500, b"secret internal detail"),
            "404_bare": (404, b"<html>not found</html>"),
            "not_json": (200, b"<html>"),
            "wrong_reference": (200, json.dumps({"system": "core_banking", "record": {**good, "txn_ref": "TXN2026DEV0008"}}).encode()),
            "wrong_type": (200, json.dumps({"system": "core_banking", "record": {**good, "debit_amount": "25000"}}).encode()),
            "too_big": (200, b"x" * 70000),
            "redirect": (302, b""),
            "slow": (200, b"{}"),
        }[Faulty.mode]
        if Faulty.mode == "slow":
            time.sleep(1.5)
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/elsewhere")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = mock.patch.dict(os.environ, {"BANK_API_KEY": KEY, "NO_PROXY": "127.0.0.1"})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.url = start(cls, service.handler)


class Service(Base):
    def get(self, path, key=KEY, method="GET"):
        request = urllib.request.Request(self.url + path, method=method, headers={"Authorization": "Bearer " + key} if key else {})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read() or b"null")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"null")

    def test_a_record_is_served_and_labelled_simulated(self):
        status, body = self.get("/v1/npci/status/TXN2026DEV0001")
        self.assertEqual((status, body["system"], body["simulated"]), (200, "npci_status", True))
        self.assertIn("Not a real bank", body["notice"])

    def test_the_vercel_rewrite_form_works(self):
        self.assertEqual(self.get("/api/index?__p=/v1/npci/status/TXN2026DEV0001")[0], 200)

    def test_key_is_required_and_the_service_fails_closed_without_one(self):
        self.assertEqual(self.get("/v1/npci/status/TXN2026DEV0001", key=None)[0], 401)
        self.assertEqual(self.get("/v1/npci/status/TXN2026DEV0001", key="wrong")[0], 401)
        with mock.patch.dict(os.environ, {"BANK_API_KEY": ""}):
            self.assertEqual(self.get("/v1/npci/status/TXN2026DEV0001", key="")[0], 503)

    def test_read_only_and_no_listing(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            self.assertEqual(self.get("/v1/npci/status/TXN2026DEV0001", method=method)[0], 405)
        for path in ("/", "/v1/npci/status/", "/data.json", "/v1/core-banking/transactions"):
            self.assertEqual(self.get(path)[1]["code"], "unknown_route")

    def test_missing_and_invalid_references(self):
        self.assertEqual(self.get("/v1/upi-switch/transactions/TXN2026DEV0001")[1]["code"], "record_not_found")
        self.assertEqual(self.get("/v1/upi-switch/transactions/nope")[0], 400)


class NoHeldOutData(unittest.TestCase):
    def test_the_service_folder_holds_no_held_out_record_or_label(self):
        folder = ROOT / "bank_api"
        files = [p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        self.assertEqual(sorted(p.relative_to(folder).as_posix() for p in files), ["api/index.py", "data.json", "vercel.json"])
        for path in files:
            text = path.read_text(encoding="utf-8")
            for forbidden in ("EVL", "eval_truth", "root_cause", "expected_action", "complaint"):
                self.assertNotIn(forbidden, text, f"{forbidden} in {path.name}")

    def test_the_snapshot_is_current(self):
        self.assertEqual(TARGET.read_text(encoding="utf-8"), snapshot())

    def test_every_served_record_is_a_development_record(self):
        for records in service.RECORDS.values():
            self.assertTrue(records and all("DEV" in ref for ref in records))


class Client(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.faulty = start(cls, Faulty)

    def bank(self, **kw):
        return HttpBanking(kw.pop("url", self.url), kw.pop("key", KEY), **kw)

    def test_same_evidence_as_the_local_files_for_every_development_reference(self):
        for n in range(1, 41):
            ref = f"TXN2026DEV{n:04d}"
            local, remote = gather_evidence(ref).to_dict(), gather_evidence(ref, self.bank()).to_dict()
            for ev in (local, remote):
                for look in ev["lookups"].values():
                    look.pop("looked_up_at")
            self.assertEqual(local, remote, ref)

    def test_conflict_and_missing_are_reported_as_found(self):
        self.assertEqual([c["code"] for c in gather_evidence("TXN2026DEV0023", self.bank()).conflicts], ["amount_mismatch"])
        ev = gather_evidence("TXN2026DEV0001", self.bank())
        self.assertEqual((ev.missing_sources, ev.unavailable_sources), (["upi_switch"], []))

    def assert_unavailable(self, bank, outcome, status=None):
        result = bank.lookup("core_banking", "TXN2026DEV0007")
        self.assertEqual((result.status, result.record, result.call["outcome"]), ("unavailable", None, outcome))
        self.assertEqual(result.call["status"], status)
        return result

    def test_refused_key(self):
        self.assert_unavailable(self.bank(key="x" * 30), "auth_failed", 401)

    def test_faults_are_unavailable_never_missing(self):
        for mode, outcome, status in [("500", "http_error", 500), ("404_bare", "http_error", 404), ("redirect", "http_error", 302),
                                      ("not_json", "malformed_response", 200), ("wrong_reference", "malformed_response", 200),
                                      ("wrong_type", "malformed_response", 200), ("too_big", "malformed_response", 200)]:
            with self.subTest(mode):
                Faulty.mode, Faulty.seen = mode, []
                result = self.assert_unavailable(self.bank(url=self.faulty), outcome, status)
                self.assertNotIn("secret internal", json.dumps([result.message, result.call]))
                self.assertEqual(len(Faulty.seen), 1)                       # no retry, no redirect followed

    def test_timeout_is_bounded_and_the_three_requests_run_together(self):
        Faulty.mode = "slow"
        started = time.monotonic()
        results = self.bank(url=self.faulty, timeout=0.5).all_systems("TXN2026DEV0007")
        self.assertLess(time.monotonic() - started, 1.3)                    # one timeout, not three in a row
        self.assertEqual({r.call["outcome"] for r in results.values()}, {"timeout"})

    def test_no_server_and_no_configuration(self):
        self.assert_unavailable(self.bank(url="http://127.0.0.1:1"), "connection_error")
        for url, key in [(None, KEY), ("https://bank.example", ""), ("http://bank.example", KEY), ("ftp://x", KEY),
                         ("https://user:pw@bank.example", KEY), (self.url, "bad\nkey")]:
            with self.subTest(url=url):
                result = self.assert_unavailable(HttpBanking(url, key), "not_configured")
                self.assertEqual(result.call["transport"], "not_sent")

    def test_no_fallback_to_the_local_files(self):
        with mock.patch("resolveupi.bank_client.MockBanking", side_effect=AssertionError("local files used")):
            ev = gather_evidence("TXN2026DEV0007", make_banking({"BANK_API_MODE": "http"}))
        self.assertEqual(ev.unavailable_sources, ["core_banking", "upi_switch", "npci_status"])
        self.assertEqual((ev.facts, ev.evidence_ids, ev.missing_sources), ({}, [], []))
        self.assertTrue(must_escalate(ev.to_dict(), [], {}))

    def test_an_invalid_reference_sends_nothing(self):
        def never(*a):
            raise AssertionError("sent")
        self.assertEqual(self.bank(transport=never).lookup("core_banking", "TXN1/../x").status, "invalid_reference")

    def test_mode_selection(self):
        self.assertIsInstance(make_banking({}), MockBanking)
        self.assertIsInstance(make_banking({"BANK_API_URL": self.url}), HttpBanking)
        self.assertIsInstance(make_banking({}, default_mode="http"), HttpBanking)
        self.assertIsInstance(make_banking({"BANK_API_MODE": "local"}, default_mode="http"), MockBanking)
        with self.assertRaises(ValueError):
            make_banking({"BANK_API_MODE": "remote"})


class Recording(Base):
    def run_case(self, banking, decision=None):
        pipeline = Pipeline(ScriptedIntakeModel(), decision or ScriptedDecisionModel(), ScriptedReplyModel(), banking)
        text = "My payment of Rs 25,000 on 10 Nov failed and money was debited. Reference TXN2026DEV0007."
        meta = {"complaint_id": "C-WEB-0001", "received_at": "2026-12-01T10:00:00+05:30", "language_hint": "en"}
        return text, meta, pipeline.run(text, meta).to_dict()

    def test_real_calls_are_listed_with_no_secret_and_masked_identifiers(self):
        _, _, result = self.run_case(HttpBanking(self.url, KEY))
        calls = result["api_calls"]
        self.assertEqual(sorted(c["system"] for c in calls), ["core_banking", "npci_status", "upi_switch"])
        for c in calls:
            self.assertEqual((c["kind"], c["method"], c["status"], c["transport"]), ("rest", "GET", 200, "loopback"))
            self.assertIn("{txn_ref}", c["path"])
            self.assertGreater(c["latency_ms"], 0)
        dump = json.dumps(calls)
        record = MockBanking().lookup("upi_switch", "TXN2026DEV0007").record
        for secret in (KEY, "Bearer", self.url, record["payer_vpa"], record["rrn"]):
            self.assertNotIn(secret, dump)

    def test_local_mode_and_stubs_are_never_shown_as_network_calls(self):
        _, _, result = self.run_case(MockBanking())
        self.assertEqual({(c["kind"], c["transport"]) for c in result["api_calls"]}, {("local", "local_file")})
        stub = HttpBanking("https://bank.example", KEY, transport=lambda request, timeout: (500, b""))
        _, _, result = self.run_case(stub)
        self.assertEqual({c["transport"] for c in result["api_calls"]}, {"test_stub"})

    def test_an_unavailable_source_is_not_treated_as_a_missing_record(self):
        class NeverAsked(ScriptedDecisionModel):
            def complete(self, *a, **k):
                raise AssertionError("Decision was asked about unavailable evidence")
        _, _, result = self.run_case(HttpBanking("http://127.0.0.1:1", KEY), NeverAsked())
        self.assertEqual((result["status"], result["recommendation"]), ("human_review", None))
        self.assertIn("does not mean there is no record", result["reasons"][0])
        self.assertFalse(result["reply"]["sent"])

    def test_llm_calls_are_listed_apart(self):
        reply = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        llm = SarvamHTTP("k-secret", "m", transport=lambda request: reply)
        with apilog.capture() as calls:
            llm.complete("system prompt", "user text")
        self.assertEqual((calls[0]["kind"], calls[0]["method"], calls[0]["transport"]), ("llm", "POST", "test_stub"))
        self.assertNotIn("k-secret", json.dumps(calls))
        self.assertNotIn("user text", json.dumps(calls))

    def test_the_calls_are_saved_in_the_audit_log_and_the_run(self):
        text, meta, result = self.run_case(HttpBanking(self.url, KEY))
        log = []
        RunStore("x", lambda: FakeConn(log)).save_run(text, meta, result)
        audit = [p for sql, p in log if "audit_log" in sql and "external_api_call" in p]
        self.assertEqual(len(audit), 3)
        steps = next(p for sql, p in log if "pipeline_runs" in sql and sql.startswith("insert"))[9]
        self.assertIn("api_activity", str(getattr(steps, "obj", steps)))


if __name__ == "__main__":
    unittest.main()

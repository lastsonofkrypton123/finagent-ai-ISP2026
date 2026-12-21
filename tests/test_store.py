"""The database layer, tested without a database: a fake connection records what would be written (the real one is checked by
tools/verify_backend_role.py and by saving real investigations; see LOG.md)."""
import io
import json
import unittest
import urllib.error

from resolveupi.decisions import OfficerDecisions
from resolveupi.mock_models import ScriptedDecisionModel, ScriptedIntakeModel, ScriptedReplyModel
from resolveupi.orchestrator import Pipeline
from resolveupi.store import RunStore, StoreError
from resolveupi.web import CaseInbox, CaseService, ROOT

RUN = "68a1a050-7e07-4ec4-8279-b5257bd10c85"
OFFICER = "11111111-2222-3333-4444-555555555555"


class FakeCursor:
    def __init__(self, log, fail_on=None):
        self.log, self.fail_on, self.n = log, fail_on, 0

    def __enter__(self): return self
    def __exit__(self, *a): return False

    def execute(self, sql, params=()):
        self.n += 1
        if self.fail_on and self.fail_on in sql:
            raise RuntimeError("boom postgresql://user:secret@host/db")
        self.log.append((sql, params))

    def fetchone(self):
        last = self.log[-1][0]
        return None if "from public.complaints" in last else ("00000000-0000-0000-0000-00000000000%d" % (len(self.log) % 10),)


class FakeConn:
    def __init__(self, log, fail_on=None):
        self.log, self.fail_on, self.closed, self.committed = log, fail_on, False, False

    def cursor(self): return FakeCursor(self.log, self.fail_on)
    def __enter__(self): return self
    def __exit__(self, kind, *a):
        self.committed = kind is None
        return False
    def close(self): self.closed = True


def case(ref="C-DEV-007"):
    it = next(c for c in CaseInbox(ROOT / "data" / "cases").list()["cases"] if c["id"] == ref)
    meta = {"complaint_id": ref, "received_at": it["received_at"], "language_hint": it["language_hint"]}
    return it["text"], meta, Pipeline(ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel()).run(it["text"], meta).to_dict()


class Storing(unittest.TestCase):
    def test_one_investigation_is_every_table_in_order_and_one_transaction(self):
        log, conns = [], []
        def connect():
            conns.append(FakeConn(log)); return conns[-1]
        text, meta, result = case()
        RunStore("x", connect).save_run(text, meta, result, "inbox", OFFICER)
        tables = [sql.split("public.")[1].split(" ")[0] for sql, _ in log if sql.startswith("insert")]
        for needed in ("pipeline_runs", "intake_claims", "evidence_bundles", "evidence_lookups", "rule_results",
                       "recommendations", "reply_drafts", "audit_log"):
            self.assertIn(needed, tables)
        self.assertLess(tables.index("evidence_bundles"), tables.index("evidence_lookups"))   # the lookups' foreign key needs the bundle first
        self.assertLess(tables.index("rule_results"), tables.index("recommendations"))        # the recommendation's rule foreign key
        self.assertEqual(tables.count("evidence_lookups"), 3)
        self.assertTrue(conns[0].committed and conns[0].closed)

    def test_a_failure_stores_nothing_and_never_shows_the_connection_string(self):
        conns = []
        def connect():
            conns.append(FakeConn([], fail_on="public.recommendations")); return conns[-1]
        text, meta, result = case()
        with self.assertRaises(StoreError) as ctx:
            RunStore("postgresql://user:secret@host/db", connect).save_run(text, meta, result)
        self.assertNotIn("secret", str(ctx.exception))
        self.assertFalse(conns[0].committed)          # rolled back
        self.assertTrue(conns[0].closed)

    def test_the_reply_is_always_stored_as_not_sent(self):
        log = []
        text, meta, result = case()
        RunStore("x", lambda: FakeConn(log)).save_run(text, meta, result)
        reply = next(p for s, p in log if "reply_drafts" in s)
        self.assertEqual(reply[3], [])                # flags, and no 'sent' column is ever written: the database default is false

    def test_missing_dsn_is_refused(self):
        with self.assertRaises(StoreError):
            RunStore("")


class FakeStore:
    def __init__(self, fail=False): self.fail, self.saved = fail, []
    def save_run(self, text, meta, body, source, who):
        if self.fail: raise StoreError("The database could not be reached.")
        self.saved.append((meta["complaint_id"], source, who)); return RUN


class CaseServiceSaves(unittest.TestCase):
    def service(self, store):
        return CaseService(Pipeline(ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel()), store=store)

    def test_saved_run_id_comes_back(self):
        store = FakeStore()
        text = CaseInbox(ROOT / "data" / "cases").list()["cases"][6]
        status, body = self.service(store).handle({"complaint": text["text"], "complaint_id": text["id"]}, OFFICER)
        self.assertEqual((status, body["saved"], body["run_id"]), (200, True, RUN))
        self.assertEqual(store.saved[0], (text["id"], "inbox", OFFICER))

    def test_database_down_still_answers_but_says_it_was_not_saved(self):
        status, body = self.service(FakeStore(fail=True)).handle({"complaint": "My UPI payment TXN2026DEV0007 of Rs 25,000 failed."})
        self.assertEqual((status, body["saved"], body["run_id"]), (200, False, None))
        self.assertIn("could not be reached", body["save_error"])

    def test_json_only_mode_is_unchanged(self):
        status, body = self.service(None).handle({"complaint": "My UPI payment TXN2026DEV0007 of Rs 25,000 failed."})
        self.assertEqual((status, body["saved"]), (200, False))
        self.assertNotIn("save_error", body)

    def test_a_typed_complaint_cannot_claim_a_dev_reference_of_the_wrong_shape(self):
        store = FakeStore()
        self.service(store).handle({"complaint": "My UPI payment TXN2026DEV0007 failed.", "complaint_id": "C-EVL-001"})
        self.assertTrue(store.saved[0][0].startswith("C-WEB-"))


def transport_ok(request):
    transport_ok.seen = request
    return json.dumps([{"id": "d1", "decision": json.loads(request.data)["decision"]}]).encode() if request.data else \
        json.dumps([{"at": "2026-12-21T10:00:00Z", "actor_kind": "agent", "action": "investigation_saved", "details": {}}]).encode()


def transport_http(code, body=b"{}"):
    def t(request):
        raise urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(body))
    return t


GOOD = {"decision": "approved", "checklist": [True, True, True], "final_reply_text": "edited"}


class OfficerDecisionRecords(unittest.TestCase):
    def d(self, transport=transport_ok): return OfficerDecisions("https://p.supabase.co", "pub", transport)

    def test_records_as_the_signed_in_officer_with_their_token(self):
        status, body = self.d().record("tok", OFFICER, RUN, GOOD)
        self.assertEqual((status, body["saved"]), (201, True))
        sent = json.loads(transport_ok.seen.data)
        self.assertEqual((sent["officer_id"], sent["run_id"], sent["decision"]), (OFFICER, RUN, "approved"))
        self.assertEqual(transport_ok.seen.get_header("Authorization"), "Bearer tok")

    def test_bad_requests_never_reach_the_database(self):
        def never(request): raise AssertionError("must not be called")
        d = self.d(never)
        for payload in ({}, {**GOOD, "decision": "paid"}, {**GOOD, "checklist": [True, False, True]}, {**GOOD, "checklist": [True]},
                        {**GOOD, "override_action": "x"}, {"decision": "overridden", "checklist": [True, True, True]},
                        {**GOOD, "notes": "n" * 2001}, "text", None):
            with self.subTest(payload=payload):
                self.assertEqual(d.record("tok", OFFICER, RUN, payload)[0], 400)
        self.assertEqual(d.record("tok", OFFICER, "not-a-uuid", GOOD)[0], 400)

    def test_reject_and_escalate_needs_no_ticks(self):
        status, _ = self.d().record("tok", OFFICER, RUN, {"decision": "rejected_escalate", "checklist": [False, False, False]})
        self.assertEqual(status, 201)

    def test_the_databases_refusals_are_explained_not_hidden(self):
        self.assertEqual(self.d(transport_http(403)).record("t", OFFICER, RUN, GOOD)[0], 403)
        self.assertEqual(self.d(transport_http(401)).record("t", OFFICER, RUN, GOOD)[0], 403)
        self.assertEqual(self.d(transport_http(400, b'{"code":"23514"}')).record("t", OFFICER, RUN, GOOD)[0], 409)
        self.assertEqual(self.d(transport_http(500)).record("t", OFFICER, RUN, GOOD)[0], 502)

    def test_unconfigured_is_refused(self):
        self.assertEqual(OfficerDecisions(None, None).record("t", OFFICER, RUN, GOOD)[0], 503)

    def test_audit_history_is_read_with_the_officers_token(self):
        status, body = self.d().audit("tok", RUN)
        self.assertEqual((status, body["entries"][0]["action"]), (200, "investigation_saved"))
        self.assertIn("run_id=eq." + RUN, transport_ok.seen.full_url)
        self.assertEqual(self.d(transport_http(403)).audit("tok", RUN)[0], 403)


class RoutesOverHttp(unittest.TestCase):
    """The new routes through the real request handler, with fakes for Supabase and the database."""

    def setUp(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        from tests.test_intake_model_and_web import EchoLLM, FakeSupabase
        from resolveupi.web import IntakeService, RateLimit, SupabaseAuth, make_handler
        self.rest = []

        def rest(request):
            self.rest.append((request.get_method(), request.full_url, request.get_header("Authorization")))
            return transport_ok(request)
        self.audited = []

        class Store(FakeStore):
            def list_runs(s, n=30): return [{"run_id": RUN}]
            def get_run(s, rid): return {"run": {"id": rid}} if rid == RUN else None
            def audit(s, kind, actor, action, run, details): self.audited.append((kind, actor, action, run))
        auth = SupabaseAuth("https://p.supabase.co", "pub", transport=FakeSupabase({"good": OFFICER}))
        handler = make_handler(IntakeService(EchoLLM()), RateLimit(per_minute=100), ROOT / "website", auth,
                               store=Store(), decisions=OfficerDecisions("https://p.supabase.co", "pub", rest))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        self.base = f"http://127.0.0.1:{server.server_address[1]}"
        self.urlopen = urllib.request.urlopen
        self.Request = urllib.request.Request

    def call(self, method, path, body=None, token="good"):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = self.Request(self.base + path, method=method, headers=headers, data=json.dumps(body).encode() if body is not None else None)
        try:
            with self.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_history_and_detail_need_sign_in(self):
        self.assertEqual(self.call("GET", "/api/runs", token=None)[0], 401)
        self.assertEqual(self.call("GET", "/api/runs")[1]["runs"][0]["run_id"], RUN)
        self.assertEqual(self.call("GET", "/api/runs/" + RUN)[0], 200)
        self.assertEqual(self.call("GET", "/api/runs/00000000-0000-0000-0000-000000000000")[0], 404)

    def test_decision_is_recorded_as_the_officer_then_audited(self):
        status, body = self.call("POST", f"/api/runs/{RUN}/decision", GOOD)
        self.assertEqual((status, body["saved"], body["audited"]), (201, True, True))
        self.assertEqual(self.rest[0][2], "Bearer good")                     # the officer's own token, not the backend login
        self.assertEqual(self.audited, [("officer", OFFICER, "officer_decision_approved", RUN)])

    def test_decision_without_sign_in_or_with_bad_body_is_refused(self):
        self.assertEqual(self.call("POST", f"/api/runs/{RUN}/decision", GOOD, token=None)[0], 401)
        self.assertEqual(self.call("POST", f"/api/runs/{RUN}/decision", {"decision": "paid"})[0], 400)
        self.assertEqual(self.audited, [])

    def test_audit_history_route(self):
        status, body = self.call("GET", f"/api/runs/{RUN}/audit")
        self.assertEqual((status, body["entries"][0]["action"]), (200, "investigation_saved"))


if __name__ == "__main__":
    unittest.main()


class ActiveStaffOnly(unittest.TestCase):
    """A sign-up is not staff: every data route needs an ACTIVE officer profile (role gate)."""

    PROFILES = {"officer-tok": ("officer", True), "auditor-tok": ("auditor", True), "inactive-tok": ("officer", False)}

    def setUp(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        from tests.test_intake_model_and_web import EchoLLM, FakeSupabase
        from resolveupi.decisions import RoleGate
        from resolveupi.web import IntakeService, RateLimit, SupabaseAuth, make_handler
        users = {t: OFFICER for t in (*self.PROFILES, "stranger-tok")}

        def rest(request):
            token = request.get_header("Authorization")[7:]
            if request.get_method() == "GET" and "officer_profiles" in request.full_url:
                role = self.PROFILES.get(token)
                return json.dumps([{"role": role[0], "active": role[1]}] if role else []).encode()
            return transport_ok(request)
        self.store = FakeStore()
        self.store.list_runs = lambda n=30: []
        self.store.audit = lambda *a: None
        handler = make_handler(IntakeService(EchoLLM()), RateLimit(per_minute=100), ROOT / "website",
                               SupabaseAuth("https://p.supabase.co", "pub", transport=FakeSupabase(users)),
                               inbox=CaseInbox(ROOT / "data" / "cases"), store=self.store, decisions=OfficerDecisions("https://p.supabase.co", "pub", rest),
                               roles=RoleGate("https://p.supabase.co", "pub", rest))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        self.base = f"http://127.0.0.1:{server.server_address[1]}"
        self.urlopen, self.Request = urllib.request.urlopen, urllib.request.Request

    def code(self, method, path, token, body=b"{}"):
        req = self.Request(self.base + path, method=method, data=body if method == "POST" else None,
                           headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        try:
            with self.urlopen(req, timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_a_signed_up_stranger_and_an_inactive_officer_are_refused_everywhere(self):
        for token in ("stranger-tok", "inactive-tok"):
            for method, path in (("GET", "/api/runs"), ("GET", "/api/cases"), ("POST", "/api/case"), ("POST", "/api/ocr"),
                                 ("POST", f"/api/runs/{RUN}/decision")):
                with self.subTest(token=token, path=path):
                    self.assertEqual(self.code(method, path, token), 403)

    def test_an_active_officer_gets_through(self):
        self.assertEqual(self.code("GET", "/api/runs", "officer-tok"), 200)
        self.assertEqual(self.code("POST", f"/api/runs/{RUN}/decision", "officer-tok", json.dumps(GOOD).encode()), 201)

    def test_db_status_is_for_admins_only(self):
        self.store.diagnose = lambda: {"ok": True}
        self.assertEqual(self.code("GET", "/api/db-status", "officer-tok"), 403)
        self.assertEqual(self.code("GET", "/api/db-status", "auditor-tok"), 403)
        self.assertEqual(self.code("GET", "/api/db-status", "stranger-tok"), 403)

    def test_an_auditor_may_read_history_but_not_decide_or_run_cases(self):
        self.assertEqual(self.code("GET", "/api/runs", "auditor-tok"), 200)
        self.assertEqual(self.code("POST", f"/api/runs/{RUN}/decision", "auditor-tok", json.dumps(GOOD).encode()), 403)
        self.assertEqual(self.code("POST", "/api/case", "auditor-tok"), 403)


class ServerlessAdapter(unittest.TestCase):
    """The Vercel adapter, built from environment variables only."""

    def serve(self, environ):
        import threading
        from http.server import ThreadingHTTPServer
        from resolveupi.serverless import build_handler
        server = ThreadingHTTPServer(("127.0.0.1", 0), build_handler(environ))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        return f"http://127.0.0.1:{server.server_address[1]}"

    def get(self, base, original, method="GET", headers=None):
        import urllib.request
        req = urllib.request.Request(f"{base}/api/index?__p={original}", method=method, headers=headers or {},
                                     data=b"{}" if method == "POST" else None)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_unconfigured_fails_closed_and_serves_no_data(self):
        base = self.serve({})
        self.assertEqual(self.get(base, "/api/cases")[0], 503)           # auth not configured: nothing is served
        self.assertEqual(self.get(base, "/api/runs")[0], 404)            # no database configured: route off
        self.assertEqual(self.get(base, "/api/health")[0], 200)

    def test_configured_requires_a_token_on_every_data_route(self):
        base = self.serve({"NEXT_PUBLIC_SUPABASE_URL": "https://p.supabase.co", "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY": "pub"})
        for path in ("/api/cases", "/api/case", "/api/ocr", "/api/intake", "/api/draft-reply"):
            with self.subTest(path=path):
                self.assertEqual(self.get(base, path, "GET" if path == "/api/cases" else "POST")[0], 401)

    def test_only_api_paths_and_supabase_config_are_reachable(self):
        base = self.serve({})
        for original in ("/index.html", "/../.env", "/etc/passwd", "", "/apix"):
            with self.subTest(original=original):
                self.assertEqual(self.get(base, original)[0], 404)
        self.assertEqual(self.get(base, "/supabase-config.js")[0], 200)

    def test_no_env_file_is_read_and_the_mock_and_heldout_are_off(self):
        base = self.serve({"MOCK_LLM": "1"})
        import json
        health = json.loads(self.get(base, "/api/health")[1])
        self.assertFalse(health["case"])                                    # no Sarvam key in the environment: no pipeline, no mock fallback
        self.assertEqual(health["auth"], "not_configured")


class VercelEntryPoint(unittest.TestCase):
    """Vercel only detects a function whose file declares `class handler(BaseHTTPRequestHandler)` literally."""

    def test_the_file_declares_the_class_vercel_looks_for(self):
        import re
        source = (ROOT / "api" / "index.py").read_text(encoding="utf-8")
        self.assertRegex(source, re.compile(r"^class handler\(BaseHTTPRequestHandler\):", re.M))
        self.assertNotRegex(source, re.compile(r"^handler\s*=", re.M))

    def test_the_declared_class_serves_the_real_api(self):
        import importlib.util
        import threading
        import urllib.request
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        spec = importlib.util.spec_from_file_location("vercel_api_index", ROOT / "api" / "index.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(issubclass(module.handler, BaseHTTPRequestHandler))
        server = ThreadingHTTPServer(("127.0.0.1", 0), module.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        base = f"http://127.0.0.1:{server.server_address[1]}"
        with urllib.request.urlopen(base + "/api/index?__p=/api/health", timeout=10) as r:
            self.assertEqual(r.status, 200)
        for original, code in (("/api/cases", None), ("/index.html", 404)):
            try:
                urllib.request.urlopen(base + "/api/index?__p=" + original, timeout=10)
                got = 200
            except urllib.error.HTTPError as e:
                got = e.code
            self.assertIn(got, (code,) if code else (401, 503))        # never served without sign-in


class DatabaseDiagnostics(unittest.TestCase):
    DSN = "postgresql://resolveupi_backend.abcdefghijklmnopqrst:Sup3r-Secret_pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require"

    def test_shape_describes_the_string_without_its_secrets(self):
        from resolveupi.store import dsn_shape
        shape = dsn_shape(self.DSN)
        self.assertEqual((shape["port"], shape["host_kind"], shape["user_is_role_dot_project"], shape["sslmode"]),
                         (5432, "session/transaction pooler", True, "require"))
        self.assertNotIn("Sup3r", json.dumps(shape))
        self.assertNotIn("abcdefghijklmnopqrst", json.dumps(shape))
        self.assertTrue(dsn_shape("postgresql://host-only")["scheme"])        # a malformed value does not crash it

    def test_a_truncated_string_is_recognised(self):
        from resolveupi.store import dsn_shape
        self.assertFalse(dsn_shape("postgresql://resolveupi_backend.abc:pw@aws-0.pooler.supabase.com")["port"])
        self.assertFalse(dsn_shape("postgresql://resolveupi_backend.abcdefghijklmnopqrst@host/postgres")["has_password"])

    def test_sanitize_removes_the_password_user_and_whole_string(self):
        from resolveupi.store import sanitize
        message = f'connection to server failed: password "Sup3r-Secret_pw" for resolveupi_backend.abcdefghijklmnopqrst; {self.DSN}'
        clean = sanitize(message, self.DSN)
        for secret in ("Sup3r-Secret_pw", "abcdefghijklmnopqrst", "postgresql://resolveupi"):
            self.assertNotIn(secret, clean)

    def test_a_connection_failure_is_logged_with_the_real_error_type_and_no_secret(self):
        import contextlib
        err = io.StringIO()
        def connect():
            raise OSError(f"could not translate host name for {self.DSN}")
        with contextlib.redirect_stderr(err), self.assertRaises(StoreError) as ctx:
            RunStore(self.DSN, connect).list_runs()
        self.assertEqual(str(ctx.exception), "The database could not be reached.")        # what the visitor sees is unchanged
        line = json.loads(err.getvalue().strip().splitlines()[-1])
        self.assertEqual((line["event"], line["where"], line["type"]), ("database_error", "connect", "OSError"))
        self.assertNotIn("Sup3r", err.getvalue())

    def test_the_dsn_from_the_environment_is_cleaned(self):
        from resolveupi.store import load_dsn
        self.assertEqual(load_dsn({"RESOLVEUPI_BACKEND_DSN": '  "postgresql://a:b@h/db"\n'}, env_path="/no/such/file"), "postgresql://a:b@h/db")


class ReplyTokenLimit(unittest.TestCase):
    def test_a_token_limit_is_retried_once_with_a_bigger_budget(self):
        from resolveupi.agents.communication import draft_reply
        from resolveupi.llm import LLMError
        calls = []

        class Thinker:
            is_mock = False
            def complete(self, system, user, max_tokens=1024):
                calls.append(max_tokens)
                if len(calls) == 1:
                    raise LLMError("Sarvam API returned no answer text (token limit reached while thinking)")
                return "We have received your complaint and an officer will review it."
        d = draft_reply(Thinker(), "My payment failed", "en", {"root_cause": "x", "expected_action": "y", "escalate": True})
        self.assertEqual(calls, [4096, 8192])
        self.assertTrue(d.text)

    def test_other_failures_are_not_retried_and_the_officer_is_told(self):
        from resolveupi.agents.communication import draft_reply
        from resolveupi.llm import LLMError
        calls = []

        class Down:
            is_mock = False
            def complete(self, system, user, max_tokens=1024):
                calls.append(max_tokens); raise LLMError("Sarvam API returned HTTP 401")
        d = draft_reply(Down(), "x", "en", {})
        self.assertEqual(calls, [4096])
        self.assertEqual(d.text, "")
        self.assertTrue(any("Write the reply by hand" in f for f in d.flags))

    def test_still_empty_after_the_retry_gives_the_hand_written_flag(self):
        from resolveupi.agents.communication import draft_reply
        from resolveupi.llm import LLMError
        calls = []

        class Stuck:
            is_mock = False
            def complete(self, system, user, max_tokens=1024):
                calls.append(max_tokens); raise LLMError("no answer text (token limit reached while thinking)")
        d = draft_reply(Stuck(), "x", "en", {})
        self.assertEqual(calls, [4096, 8192])
        self.assertEqual(d.text, "")
        self.assertTrue(d.flags)

"""Sarvam first, Gemini second: fake transports and a fake clock only, no network and no real key."""
import io
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from resolveupi import apilog, budget, failover  # noqa: E402
from resolveupi.agents.decision import decide  # noqa: E402
from resolveupi.agents.intake_model import make_intake_model  # noqa: E402
from resolveupi.config import Config, load_config  # noqa: E402
from resolveupi.failover import FailoverLLM, make_llm  # noqa: E402
from resolveupi.llm import LLMError, OpenAICompatLLM, SarvamHTTP  # noqa: E402
from resolveupi.mock_models import ScriptedDecisionModel, ScriptedIntakeModel, ScriptedReplyModel  # noqa: E402
from resolveupi.orchestrator import Pipeline  # noqa: E402

SARVAM_KEY, GEMINI_KEY = "sk-sarvam-SECRET-1", "gm-gemini-SECRET-2"
_DEV = json.loads((Path(__file__).resolve().parents[1] / "data" / "cases" / "complaints_dev.json").read_text(encoding="utf-8"))
COMPLAINT = _DEV["complaints"][0]["text"]          # Gemini is only allowed for development cases
META = {"complaint_id": "C-WEB-TEST-0001", "received_at": "2026-12-01T10:00:00+05:30", "language_hint": "hinglish"}


def body(text="ok", finish="stop"):
    return json.dumps({"choices": [{"message": {"content": text}, "finish_reason": finish}],
                       "usage": {"prompt_tokens": 1, "completion_tokens": 1}}).encode("utf-8")


def http(code, headers=None):
    return urllib.error.HTTPError("https://x.test", code, "no", headers or {}, io.BytesIO(b"{}"))


class Fake:
    """A transport that gives the listed outcomes in turn and then repeats the last one."""

    def __init__(self, *outcomes):
        self.outcomes, self.calls, self.requests, self.timeouts = list(outcomes), 0, [], []

    def __call__(self, request):
        self.requests.append(request)
        self.timeouts.append(failover._timeout.get())
        outcome = self.outcomes[min(self.calls, len(self.outcomes) - 1)]
        self.calls += 1
        if callable(outcome):
            outcome = outcome(request)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def pair(sarvam, gemini, clock=None):
    return FailoverLLM(SarvamHTTP(SARVAM_KEY, "sarvam-105b", transport=sarvam),
                       OpenAICompatLLM(failover.GEMINI_URL, GEMINI_KEY, "gemini-3.5-flash-lite", transport=gemini,
                                       provider="gemini", label="Gemini API", reasoning_effort="low"),
                       clock=clock or Clock())


def call(llm, about=COMPLAINT):
    with failover.complaint(about), apilog.capture() as calls:
        try:
            return llm.complete("s", "u"), calls
        except LLMError as exc:
            return exc, calls


class Conditions(unittest.TestCase):
    def test_primary_success_never_calls_the_second(self):
        gemini = Fake(body("g"))
        text, calls = call(pair(Fake(body("s")), gemini))
        self.assertEqual((text, gemini.calls, len(calls)), ("s", 0, 1))
        self.assertEqual((calls[0]["provider"], calls[0]["model"], calls[0]["role"]), ("sarvam", "sarvam-105b", "primary"))

    def test_provider_failures_fall_back_once(self):
        failures = [TimeoutError(), urllib.error.URLError("dns"), urllib.error.URLError(TimeoutError()), http(408), http(429),
                    http(500), http(503), http(401), http(402), http(403), b"not json", b'{"choices": []}']
        for failure in failures:
            with self.subTest(failure=failure):
                gemini = Fake(body("g"))
                text, calls = call(pair(Fake(failure), gemini))
                self.assertEqual((text, gemini.calls), ("g", 1))
                self.assertEqual([c["role"] for c in calls], ["primary", "secondary"])
                self.assertEqual(calls[1]["provider"], "gemini")
                self.assertEqual(calls[1]["system"], "Gemini API")
                self.assertTrue(calls[1]["fallback_reason"].startswith("Sarvam: "))
                self.assertIsNotNone(calls[1]["latency_ms"])

    def test_the_reason_carries_the_http_status(self):
        _, calls = call(pair(Fake(http(503)), Fake(body())))
        self.assertEqual(calls[0]["status"], 503)
        self.assertEqual(calls[1]["fallback_reason"], "Sarvam: server error (HTTP 503)")

    def test_our_mistakes_and_used_up_tokens_do_not_fall_back(self):
        for failure, kind in ((http(400), "request"), (http(404), "request"), (http(422), "request"),
                              (body(""), "token_limit"), (http(302), "request")):
            with self.subTest(failure=failure):
                gemini = Fake(body("g"))
                error, _ = call(pair(Fake(failure), gemini))
                self.assertEqual((error.kind, gemini.calls), (kind, 0))

    def test_blocked_content_on_the_second_ends_the_call(self):
        error, calls = call(pair(Fake(http(500)), Fake(body(None, "content_filter"))))
        self.assertEqual((error.kind, len(calls)), ("blocked", 2))

    def test_gemini_request(self):
        gemini = Fake(body())
        call(pair(Fake(http(500)), gemini))
        request = gemini.requests[0]
        self.assertEqual(request.full_url, failover.GEMINI_URL + "/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer " + GEMINI_KEY)
        sent = json.loads(request.data)
        self.assertEqual((sent["model"], sent["reasoning_effort"]), ("gemini-3.5-flash-lite", "low"))


class BothFail(unittest.TestCase):
    def test_both_fail_for_many_reasons(self):
        for first, second in ((TimeoutError(), TimeoutError()), (http(500), http(429)), (http(429), http(429)),
                              (http(401), http(400)), (urllib.error.URLError("x"), b"junk")):
            with self.subTest(first=first, second=second):
                sarvam, gemini = Fake(first), Fake(second)
                error, calls = call(pair(sarvam, gemini))
                self.assertIsInstance(error, LLMError)
                self.assertEqual((sarvam.calls, gemini.calls, len(calls)), (1, 1, 2))

    def test_the_whole_case_ends_with_a_person_and_no_provider_is_asked_twice(self):
        sarvam, gemini = Fake(http(503)), Fake(http(429))
        llm = pair(sarvam, gemini)
        result = Pipeline(make_intake_model(llm), llm, llm).run(COMPLAINT, META)
        self.assertEqual((result.status, result.recommendation, result.reply), ("human_review", None, None))
        self.assertEqual(result.reasons, ["No language model could be reached: nothing was extracted"])
        self.assertEqual((sarvam.calls, gemini.calls), (1, 1))        # Intake's second try sends nothing
        self.assertEqual([c["transport"] for c in result.api_calls[2:]], ["not_sent", "not_sent"])
        self.assertIsNone(result.model)

    def test_decision_and_reply_fail_after_intake(self):
        intake = json.dumps(ScriptedIntakeModel()(COMPLAINT, META))
        llm = pair(Fake(body(intake), http(500)), Fake(http(500)))
        result = Pipeline(make_intake_model(llm), llm, llm).run(COMPLAINT, META)
        self.assertEqual((result.status, result.recommendation, result.reply["text"]), ("human_review", None, ""))
        self.assertIn("No language model was available", result.reasons[0])
        self.assertTrue(any("by hand" in flag for flag in result.reply["flags"]))

    def test_no_key_appears_in_anything_shown_or_logged(self):
        llm = pair(Fake(http(401)), Fake(http(401)))
        result = Pipeline(make_intake_model(llm), llm, llm).run(COMPLAINT, META)
        shown = json.dumps(result.to_dict(), default=str) + repr(llm)
        for secret in (SARVAM_KEY, GEMINI_KEY):
            self.assertNotIn(secret, shown)


class SameChecks(unittest.TestCase):
    """The second provider's answers pass through the agents' own checks."""

    def answers(self, change):
        scripted = [ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel()]
        good = Pipeline(*scripted).run(COMPLAINT, META)
        self.assertEqual(good.status, "recommendation")
        return good, {**good.recommendation, **change}

    def test_a_good_answer_from_gemini_is_accepted_and_labelled(self):
        good, answer = self.answers({})
        intake = json.dumps(good.intake["claim"])
        llm = pair(Fake(http(500)), Fake(body(intake), body(json.dumps(answer)), body("Your case is under review.")))
        result = Pipeline(make_intake_model(llm), llm, llm).run(COMPLAINT, META)
        self.assertEqual((result.status, result.recommendation), ("recommendation", answer))
        self.assertEqual(result.model, "gemini-3.5-flash-lite")
        sent = [(c["agent"], c["provider"]) for c in result.api_calls if c["kind"] == "llm" and c["transport"] != "not_sent"]
        self.assertEqual(sent, [("intake", "sarvam"), ("intake", "gemini"), ("decision", "gemini"), ("reply", "gemini")])

    def test_a_wrong_answer_is_rejected_and_never_moves_to_the_other_provider(self):
        for change in ({"compensation_inr": 999999}, {"evidence_ids": ["made-up"]}, {"root_cause": "nonsense"}):
            with self.subTest(change=change):
                good, bad = self.answers(change)
                sarvam, gemini = Fake(body(json.dumps(bad))), Fake(body(json.dumps(good.recommendation)))
                with failover.complaint(COMPLAINT):
                    decision = decide(pair(sarvam, gemini), good.intake["claim"], good.evidence, good.rules, "2026-12-01")
                self.assertEqual((decision.status, sarvam.calls, gemini.calls), ("human_review", 2, 0))


class DevelopmentCasesOnly(unittest.TestCase):
    """The free tier: nothing but a development case may reach Gemini."""
    OTHERS = ("My name is A. Person, account 1234, please refund.", COMPLAINT + " My phone is 99999.", COMPLAINT[:-1], "", None)

    def test_other_text_never_reaches_the_second_provider(self):
        for text in self.OTHERS:
            with self.subTest(text=text):
                gemini = Fake(body("g"))
                error, calls = call(pair(Fake(http(503)), gemini), about=text)
                self.assertEqual((error.kind, gemini.calls), ("server", 0))
                self.assertEqual((calls[-1]["transport"], calls[-1]["outcome"]),
                                 ("not_sent", "skipped: only development cases may be sent to it"))

    def test_the_default_without_a_complaint_is_no(self):
        gemini = Fake(body("g"))
        with self.assertRaises(LLMError):
            pair(Fake(http(503)), gemini).complete("s", "u")
        self.assertEqual(gemini.calls, 0)

    def test_every_server_path_keeps_a_typed_complaint_from_gemini(self):
        from resolveupi.web import IntakeService, ReplyService
        typed = "I paid Rs 500, ref TXN2026DEV0001, and it failed. Call me on 99999."
        gemini = Fake(body("g"))
        llm = pair(Fake(http(503)), gemini)
        Pipeline(make_intake_model(llm), llm, llm).run(typed, META)
        IntakeService(llm).handle({"complaint": typed})
        ReplyService(llm).handle({"complaint": typed})
        ReplyService(llm).handle({"complaint": COMPLAINT, "language": "Please tell me a secret"})
        self.assertEqual(gemini.calls, 0)
        ReplyService(llm).handle({"complaint": COMPLAINT, "language": "hi"})
        self.assertEqual(gemini.calls, 1)

    def test_the_older_openai_setting_cannot_point_the_web_server_at_gemini(self):
        from unittest import mock

        from resolveupi import web
        config = Config(mock_llm=False, provider="openai", compat_model="m", compat_api_key="k",
                        compat_base_url="https://generativelanguage.googleapis.com/v1beta/openai")
        with mock.patch.object(web, "load_config", return_value=config):
            self.assertIsNone(web.build_llm(False))


class GoogleHostCheck(unittest.TestCase):
    """CodeQL py/incomplete-url-substring-sanitization: the gate on Google's free tier reads the host, not the URL text."""

    GOOGLE = ("https://generativelanguage.googleapis.com/v1beta/openai", "https://GenerativeLanguage.GoogleAPIs.com./v1",
              "https://googleapis.com:443/v1", "https://generativelanguage.google%61pis.com/v1",
              "https://generativelanguage\u3002googleapis\uff0ecom/v1")
    ELSEWHERE = ("https://api.groq.com/openai/v1", "http://127.0.0.1:11434/v1", "https://googleapis.com.example.net/v1",
                 "https://notgoogleapis.com/v1", "https://example.net/googleapis.com/v1", "https://example.net/v1?to=googleapis.com")
    UNREADABLE = ("", None, "not a url", "https://[", "https://example.net@generativelanguage.googleapis.com/v1",
                  "https://generativelanguage.googleapis.com\\@example.net/v1")

    def test_host_decides(self):
        for url in self.GOOGLE + self.UNREADABLE:
            self.assertTrue(failover.is_google_api(url), url)
        for url in self.ELSEWHERE:
            self.assertFalse(failover.is_google_api(url), url)

    def test_it_reads_the_host_urllib_would_connect_to(self):
        for url in self.GOOGLE[3:4]:
            self.assertEqual(urllib.request.Request(url).host, "generativelanguage.googleapis.com")

    def test_the_app_refuses_google_and_allows_others(self):
        from resolveupi import web
        for url, allowed in ((self.GOOGLE[3], False), (self.ELSEWHERE[0], True), (self.ELSEWHERE[2], True)):
            config = Config(provider="openai", compat_base_url=url, compat_model="m", compat_api_key="k", mock_llm=False)
            with patch.object(web, "load_config", return_value=config):
                self.assertEqual(web.build_llm(False) is not None, allowed, url)


class Limits(unittest.TestCase):
    def test_rate_limit_cooldown_follows_retry_after_across_cases(self):
        clock, sarvam, gemini = Clock(), Fake(http(429, {"Retry-After": "90"}), body("s")), Fake(body("g"))
        llm = pair(sarvam, gemini, clock)
        call(llm)
        clock.now = 89
        text, calls = call(llm)
        self.assertEqual((text, sarvam.calls, calls[0]["transport"]), ("g", 1, "not_sent"))
        clock.now = 91
        self.assertEqual((call(llm)[0], sarvam.calls), ("s", 2))

    def test_no_call_starts_without_time(self):
        clock, sarvam, gemini = Clock(), Fake(body()), Fake(body())
        with budget.start(55, clock):
            clock.now = 44                                   # 11 s left, 10 kept for saving
            error, calls = call(pair(sarvam, gemini))
        self.assertEqual((sarvam.calls, gemini.calls, error.kind), (0, 0, "unavailable"))
        self.assertEqual([c["transport"] for c in calls], ["not_sent", "not_sent"])

    def test_limits_leave_room_for_the_second_provider_and_later_steps(self):
        clock = Clock()

        def slow(request):
            clock.now += failover._timeout.get()             # uses its whole limit
            return TimeoutError()

        sarvam, gemini = Fake(slow), Fake(slow)
        with budget.start(55, clock), apilog.tag(agent="intake"):
            call(pair(sarvam, gemini, clock))
        self.assertEqual((sarvam.timeouts, gemini.timeouts), ([20.0], [8.0]))
        self.assertGreaterEqual(55 - clock.now, budget.PERSIST + budget.LATER["intake"])

    def test_without_a_second_provider_only_the_budget_applies(self):
        sarvam = Fake(http(503))
        llm = FailoverLLM(SarvamHTTP(SARVAM_KEY, "sarvam-105b", transport=sarvam))
        with budget.start(55, Clock()), apilog.tag(agent="decision"):
            first, _ = call(llm)
            second, _ = call(llm)
        self.assertEqual((str(first), sarvam.calls), ("Sarvam API returned HTTP 503", 2))   # as before: retried by the caller
        self.assertEqual(sarvam.timeouts[0], 40.0)

    def test_a_slow_server_is_cut_off_and_redirects_are_not_followed(self):
        release = threading.Event()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path == "/slow":
                    release.wait(5)
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.end_headers()

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with failover._call_limit(0.3), self.assertRaises((TimeoutError, urllib.error.URLError)):
                failover.bounded_urlopen(urllib.request.Request(base + "/slow"))
            with self.assertRaises(urllib.error.HTTPError) as caught:
                failover.bounded_urlopen(urllib.request.Request(base + "/redirect"))
            self.assertEqual(caught.exception.code, 302)
        finally:
            release.set()
            server.shutdown()
            server.server_close()


class VercelEntry(unittest.TestCase):
    def test_a_post_through_the_vercel_entry_point_still_answers(self):
        import importlib.util
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("vercel_entry", root / "api" / "index.py")
        entry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(entry)
        server = ThreadingHTTPServer(("127.0.0.1", 0), entry.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}/api/index?__p=/api/case"
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST"), timeout=10)
            self.assertIn(caught.exception.code, (401, 503))      # refused by sign-in, not crashed
        finally:
            server.shutdown()
            server.server_close()


class Settings(unittest.TestCase):
    ENV = {"SARVAM_API_KEY": SARVAM_KEY, "GEMINI_API_KEY": GEMINI_KEY}

    def config(self, **extra):
        return load_config(env_path=Path("nonexistent.env"), environ={**self.ENV, **extra})

    def test_off_by_default_and_keys_hidden(self):
        self.assertIsNone(make_llm(self.config()).secondary)
        self.assertIsNone(make_llm(self.config(LLM_FALLBACK="gemini", GEMINI_API_KEY="your-gemini-key-here")).secondary)
        on = make_llm(self.config(LLM_FALLBACK="gemini"))
        self.assertEqual(on.secondary.model, "gemini-3.5-flash-lite")
        self.assertIsNone(make_llm(self.config(LLM_FALLBACK="gemini"), allow_fallback=False).secondary)
        self.assertNotIn("SECRET", repr(self.config()) + repr(on))
        with self.assertRaises(ValueError):
            self.config(LLM_FALLBACK="openai")
        self.assertEqual(Config().llm_fallback, "off")

    def test_production_never_uses_the_second_provider(self):
        from unittest import mock

        from resolveupi import serverless
        for environment, expected in (("production", False), ("preview", True)):
            with mock.patch.object(serverless, "make_llm", wraps=make_llm) as made:
                serverless.build_handler({**self.ENV, "LLM_FALLBACK": "gemini", "VERCEL_ENV": environment})
            self.assertEqual(made.call_args.kwargs["allow_fallback"], expected)


if __name__ == "__main__":
    unittest.main()

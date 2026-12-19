import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

from resolveupi.config import DEFAULT_MODEL, load_config, parse_env_text
from resolveupi.llm import ClaudeLLM, LLMError, MockLLM, SarvamLLM, get_llm


class ConfigTests(unittest.TestCase):
    def test_parse_skips_comments_and_strips_quotes(self):
        v = parse_env_text('# c\n\nA=1\nB = "two"\nC=\'3\'\nnoequals\n')
        self.assertEqual(v, {"A": "1", "B": "two", "C": "3"})

    def test_defaults_are_safe_with_no_env_file(self):
        cfg = load_config(env_path=Path("/nonexistent/.env"), environ={})
        self.assertTrue(cfg.mock_llm)
        self.assertEqual(cfg.model, DEFAULT_MODEL)
        self.assertIsNone(cfg.api_key)

    def test_environment_overrides_env_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text("CLAUDE_MODEL=file-model\nMOCK_LLM=1\n", encoding="utf-8")
            cfg = load_config(env_path=p, environ={"CLAUDE_MODEL": "env-model", "MOCK_LLM": "0"})
        self.assertEqual(cfg.model, "env-model")
        self.assertFalse(cfg.mock_llm)

    def test_placeholder_key_is_not_a_key(self):
        cfg = load_config(env_path=Path("/nonexistent"), environ={"ANTHROPIC_API_KEY": "your-api-key-here"})
        self.assertIsNone(cfg.api_key)

    def test_bad_mock_flag_is_rejected(self):
        with self.assertRaises(ValueError):
            load_config(env_path=Path("/nonexistent"), environ={"MOCK_LLM": "maybe"})

    def test_repr_hides_the_key(self):
        cfg = load_config(env_path=Path("/nonexistent"), environ={"ANTHROPIC_API_KEY": "sk-secret-123"})
        self.assertNotIn("sk-secret-123", repr(cfg))
        self.assertEqual(cfg.api_key, "sk-secret-123")


class MockTests(unittest.TestCase):
    def test_returns_canned_reply_by_substring_else_default(self):
        m = MockLLM({"refund": '{"a": 1}'}, default="{}")
        self.assertEqual(m.complete("s", "I want a refund"), '{"a": 1}')
        self.assertEqual(m.complete("s", "other"), "{}")
        self.assertTrue(m.is_mock)
        self.assertEqual(len(m.calls), 2)

    def test_mock_is_the_default_and_makes_no_network_call(self):
        cfg = load_config(env_path=Path("/nonexistent"), environ={})
        self.assertTrue(get_llm(cfg).is_mock)

    def test_live_mode_without_key_fails_clearly(self):
        cfg = load_config(env_path=Path("/nonexistent"), environ={"MOCK_LLM": "0"})
        with self.assertRaises(LLMError):
            get_llm(cfg)


class ClaudeTests(unittest.TestCase):
    def test_request_shape_and_text_extraction(self):
        seen = {}

        def transport(req):
            seen["url"] = req.full_url
            seen["headers"] = {k.lower(): v for k, v in req.header_items()}
            seen["body"] = json.loads(req.data)
            return json.dumps({"content": [{"type": "text", "text": "hi "}, {"type": "text", "text": "there"}]}).encode()

        llm = ClaudeLLM("sk-test", "some-model", transport)
        self.assertEqual(llm.complete("sys", "user text"), "hi there")
        self.assertEqual(seen["headers"]["x-api-key"], "sk-test")
        self.assertEqual(seen["body"]["model"], "some-model")
        self.assertEqual(seen["body"]["system"], "sys")
        self.assertFalse(llm.is_mock)

    def test_failures_become_llmerror_without_the_key(self):
        def http_error(req):
            raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b""))

        def bad_json(req):
            return b"not json"

        for transport in (http_error, bad_json):
            llm = ClaudeLLM("sk-secret-xyz", "m", transport)
            with self.assertRaises(LLMError) as ctx:
                llm.complete("s", "u")
            self.assertNotIn("sk-secret-xyz", str(ctx.exception))
        self.assertNotIn("sk-secret-xyz", repr(llm))


class SupabaseUrlShape(unittest.TestCase):
    def test_path_is_stripped_so_callers_add_their_own(self):
        for given in ("https://abc.supabase.co", "https://abc.supabase.co/", "https://abc.supabase.co/rest/v1/"):
            cfg = load_config(environ={"NEXT_PUBLIC_SUPABASE_URL": given}, env_path=Path("no-such.env"))
            self.assertEqual(cfg.supabase_url, "https://abc.supabase.co")

    def test_empty_stays_unset(self):
        self.assertIsNone(load_config(environ={}, env_path=Path("no-such.env")).supabase_url)


if __name__ == "__main__":
    unittest.main()


class _FakeSarvam:
    """Stands in for the sarvamai client; records the call, returns a fixed reply."""
    def __init__(self, fail=False):
        from types import SimpleNamespace as NS
        self.kwargs, self.fail, self._NS = None, fail, NS
        self.chat = NS(completions=self._completions)

    def _completions(self, **kwargs):
        self.kwargs = kwargs
        if self.fail:
            raise RuntimeError("secret sk_test detail")
        NS = self._NS
        return NS(choices=[NS(message=NS(content="नमस्ते"))],
                  usage=NS(prompt_tokens=5, completion_tokens=2))


class SarvamTests(unittest.TestCase):
    def test_provider_defaults_to_claude_and_rejects_unknown(self):
        self.assertEqual(load_config(env_path=Path("/nonexistent/.env"), environ={}).provider, "claude")
        with self.assertRaises(ValueError):
            load_config(env_path=Path("/nonexistent/.env"), environ={"LLM_PROVIDER": "gpt"})

    def test_sarvam_placeholder_key_is_not_a_key_and_repr_hides_key(self):
        env = {"LLM_PROVIDER": "sarvam", "SARVAM_API_KEY": "your-sarvam-key-here"}
        self.assertIsNone(load_config(env_path=Path("/nonexistent/.env"), environ=env).sarvam_api_key)
        cfg = load_config(env_path=Path("/nonexistent/.env"), environ={"SARVAM_API_KEY": "sk_real"})
        self.assertNotIn("sk_real", repr(cfg))

    def test_live_sarvam_without_key_fails_clearly(self):
        cfg = load_config(env_path=Path("/nonexistent/.env"), environ={"MOCK_LLM": "0", "LLM_PROVIDER": "sarvam"})
        with self.assertRaises(LLMError):
            get_llm(cfg)

    def test_request_shape_text_and_usage(self):
        fake = _FakeSarvam()
        llm = SarvamLLM("k", "sarvam-105b", client=fake)
        self.assertEqual(llm.complete("sys", "hi", max_tokens=50), "नमस्ते")
        self.assertEqual(fake.kwargs["model"], "sarvam-105b")
        self.assertEqual(fake.kwargs["max_tokens"], 50)
        self.assertEqual(fake.kwargs["messages"], [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}])
        self.assertEqual(llm.usage, {"input_tokens": 5, "output_tokens": 2})
        self.assertFalse(llm.is_mock)

    def test_failures_become_llmerror_without_details(self):
        with self.assertRaises(LLMError) as ctx:
            SarvamLLM("k", "m", client=_FakeSarvam(fail=True)).complete("s", "u")
        self.assertNotIn("sk_test", str(ctx.exception))


class OpenAICompat(unittest.TestCase):
    def test_get_llm_and_complete(self):
        import json as _j
        from resolveupi.config import load_config
        from resolveupi.llm import LLMError, OpenAICompatLLM, get_llm
        cfg = load_config(environ={"MOCK_LLM": "0", "LLM_PROVIDER": "openai", "OPENAI_COMPAT_BASE_URL": "https://x.test/v1/",
                                   "OPENAI_COMPAT_MODEL": "m1", "OPENAI_COMPAT_API_KEY": "k"}, env_path=Path("nonexistent.env"))
        llm = get_llm(cfg)
        self.assertIsInstance(llm, OpenAICompatLLM)
        seen = {}

        def transport(request):
            seen["url"], seen["auth"], seen["body"] = request.full_url, request.get_header("Authorization"), _j.loads(request.data)
            return _j.dumps({"choices": [{"message": {"content": "hello"}}], "usage": {"prompt_tokens": 3, "completion_tokens": 1}})
        llm._transport = transport
        self.assertEqual(llm.complete("s", "u"), "hello")
        self.assertEqual((seen["url"], seen["auth"], seen["body"]["model"]), ("https://x.test/v1/chat/completions", "Bearer k", "m1"))
        self.assertEqual(llm.usage, {"input_tokens": 3, "output_tokens": 1})
        bad = load_config(environ={"MOCK_LLM": "0", "LLM_PROVIDER": "openai"}, env_path=Path("nonexistent.env"))
        with self.assertRaises(LLMError):
            get_llm(bad)

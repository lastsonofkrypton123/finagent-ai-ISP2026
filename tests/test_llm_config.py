import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

from resolveupi.config import DEFAULT_MODEL, load_config, parse_env_text
from resolveupi.llm import ClaudeLLM, LLMError, MockLLM, get_llm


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
            p.write_text("CLAUDE_MODEL=file-model\nMOCK_LLM=1\n")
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


if __name__ == "__main__":
    unittest.main()

import io
import json
import unittest
import urllib.error
from pathlib import Path

from resolveupi.config import load_config
from resolveupi.supabase_client import SupabaseClient, SupabaseError, get_supabase


class SupabaseTests(unittest.TestCase):
    def test_select_builds_request_and_parses_rows(self):
        seen = {}

        def transport(request):
            seen["url"] = request.full_url
            seen["headers"] = {k.lower(): v for k, v in request.header_items()}
            return json.dumps([{"id": 1, "name": "a"}]).encode()

        client = SupabaseClient("https://x.supabase.co/", "k", transport)
        rows = client.select("todos", "id,name", {"id": "eq.1"}, limit=5)
        self.assertEqual(rows, [{"id": 1, "name": "a"}])
        self.assertTrue(seen["url"].startswith("https://x.supabase.co/rest/v1/todos?"))
        self.assertIn("select=id%2Cname", seen["url"])
        self.assertIn("limit=5", seen["url"])
        self.assertEqual(seen["headers"]["apikey"], "k")

    def test_http_error_becomes_supabase_error(self):
        def transport(request):
            raise urllib.error.HTTPError(request.full_url, 401, "no", {}, io.BytesIO(b""))

        with self.assertRaises(SupabaseError):
            SupabaseClient("https://x.supabase.co", "k", transport).select("t")

    def test_repr_hides_key(self):
        self.assertNotIn("secret", repr(SupabaseClient("https://x.supabase.co", "secret")))

    def test_unconfigured_raises(self):
        cfg = load_config(env_path=Path("/nonexistent/.env"), environ={})
        with self.assertRaises(SupabaseError):
            get_supabase(cfg)

    def test_config_reads_supabase_values_and_ignores_placeholder(self):
        cfg = load_config(env_path=Path("/nonexistent/.env"), environ={
            "NEXT_PUBLIC_SUPABASE_URL": "https://x.supabase.co",
            "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY": "your-supabase-publishable-key-here"})
        self.assertEqual(cfg.supabase_url, "https://x.supabase.co")
        self.assertIsNone(cfg.supabase_key)
        self.assertNotIn("your-supabase", repr(cfg))


if __name__ == "__main__":
    unittest.main()

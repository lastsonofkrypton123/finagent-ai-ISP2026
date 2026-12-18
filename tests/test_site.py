"""Checks for the public website in site/. The site ships to browsers, so nothing secret may live there."""
import base64
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".svg", ".md"}


def site_files():
    return [p for p in SITE.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES]


class WalkthroughData(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SITE / "data" / "walkthrough.json").read_text(encoding="utf-8"))

    def test_marked_synthetic_and_mock(self):
        self.assertIs(self.data["synthetic"], True)
        self.assertIs(self.data["mock_model"], True)

    def test_only_development_cases_are_used(self):
        for run in self.data["runs"]:
            self.assertRegex(run["complaint_id"], r"^C-DEV-\d{3}$")
            self.assertNotIn("EVL", json.dumps(run))  # held-out references look like TXN2026EVL...

    def test_no_answer_key_fields_and_no_wall_clock(self):
        text = json.dumps(self.data)
        self.assertNotIn("eval_truth", text)
        self.assertNotIn("looked_up_at", text)  # keeps the file identical on every build
        for run in self.data["runs"]:
            self.assertNotIn("ground_truth", run)

    def test_script_copy_matches_json(self):
        js = (SITE / "data" / "walkthrough.js").read_text(encoding="utf-8")
        payload = json.dumps(self.data, ensure_ascii=False, indent=1)
        self.assertEqual(js, "window.WALKTHROUGH = " + payload + ";\n")

    def test_every_run_is_a_recommendation_with_cited_evidence(self):
        for run in self.data["runs"]:
            self.assertEqual(run["status"], "recommendation")
            self.assertTrue(run["recommendation"]["evidence_ids"] or run["recommendation"]["escalate"])


class NothingSecretShips(unittest.TestCase):
    def test_no_jwt_with_a_privileged_role(self):
        for path in site_files():
            for token in re.findall(r"eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}", path.read_text(encoding="utf-8", errors="ignore")):
                payload = token.split(".")[1]
                role = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))).get("role")
                self.assertEqual(role, "anon", f"{path.relative_to(ROOT)} holds a JWT with role {role!r}")

    def test_no_private_key_markers_or_service_key_values(self):
        for path in site_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertNotRegex(text, r"sb_secret_\w+", str(path))
            self.assertNotIn("-----BEGIN", text, str(path))
            self.assertNotRegex(text, r"sk-ant-[\w-]{10,}", str(path))

    def test_config_keeps_the_public_warning(self):
        text = (SITE / "js" / "config.js").read_text(encoding="utf-8")
        self.assertIn("PUBLIC", text)
        self.assertIn("service_role", text)  # the warning names the key that must never be added

    def test_pages_use_no_inner_html_for_recorded_text(self):
        # app.js inserts recorded run text with textContent; the one innerHTML is the locally generated QR svg
        uses = re.findall(r"\.innerHTML\s*=", (SITE / "js" / "app.js").read_text(encoding="utf-8"))
        self.assertEqual(len(uses), 1)


class TheFiveSectionsExist(unittest.TestCase):
    def test_index_has_each_view_and_the_login_page_exists(self):
        html = (SITE / "index.html").read_text(encoding="utf-8")
        for view in ("overview", "how", "try", "proof", "team"):
            self.assertIn(f'id="{view}" data-view', html)
        self.assertIn("Not financial advice", html)
        self.assertIn("Synthetic data only", html)
        self.assertTrue((SITE / "login.html").exists())


if __name__ == "__main__":
    unittest.main()

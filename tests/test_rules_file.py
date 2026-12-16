import json
import re
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "rules" / "rules.json"
REQUIRED = ("id", "category", "deadline", "amount", "source", "publication_date",
            "currency_status", "last_verified_date")
USAGES = {"labelled_demo_only", "needs_human_review", "blocked"}


class RulesFile(unittest.TestCase):
    def setUp(self):
        self.rules = json.loads(PATH.read_text(encoding="utf-8"))["rules"]

    def test_every_adr_0006_field_is_present(self):
        for r in self.rules:
            for f in REQUIRED:
                self.assertIn(f, r, f"{r.get('id')} lacks {f}")

    def test_ids_unique(self):
        ids = [r["id"] for r in self.rules]
        self.assertEqual(len(ids), len(set(ids)))

    def test_source_has_name_and_https_url(self):
        for r in self.rules:
            self.assertTrue(r["source"]["name"])
            self.assertTrue(r["source"]["url"].startswith("https://"))

    def test_dates_are_iso_or_explicitly_missing(self):
        for r in self.rules:
            pub = r["publication_date"]
            if pub is None:
                self.assertIn("publication_date_status", r)
            else:
                self.assertRegex(pub, r"^\d{4}-\d{2}(-\d{2})?$")
            self.assertRegex(r["last_verified_date"], r"^\d{4}-\d{2}-\d{2}$")

    def test_no_rule_is_claimed_current(self):
        for r in self.rules:
            self.assertNotRegex(r["currency_status"].lower(), r"^(current|in_force|verified)")

    def test_2019_circular_is_unverified_and_demo_only(self):
        for r in self.rules:
            if r["id"].startswith("RBI-2019-67"):
                self.assertEqual(r["currency_status"], "unverified")
                self.assertEqual(r["usage"], "labelled_demo_only")

    def test_usage_is_valid_and_risky_rules_are_not_applicable(self):
        for r in self.rules:
            self.assertIn(r["usage"], USAGES)
        future = [r for r in self.rules if r["id"].startswith("RBI-2026")]
        self.assertTrue(all(r["usage"] == "blocked" for r in future))

    def test_draft_compensation_figures_are_not_used_as_amounts(self):
        for r in self.rules:
            self.assertNotEqual(r["amount"].get("max_compensation_inr"), 29412)


if __name__ == "__main__":
    unittest.main()

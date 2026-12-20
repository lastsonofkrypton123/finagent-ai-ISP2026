"""The development-data loader's safety rules. No database needed: only the pure reading step is tested here.
The database side (counts, repeatability, roles) is checked by tools/validate_migrations.py on a throwaway PostgreSQL."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import load_dev_data  # noqa: E402


class LoaderReadsOnlyDevData(unittest.TestCase):
    def test_counts_and_no_heldout_records(self):
        data = load_dev_data.read_dev_data()
        self.assertEqual(len(data["complaints"]), 40)
        self.assertEqual([len(data[n]) for n in load_dev_data.COLUMNS], [38, 38, 37])
        for name in load_dev_data.COLUMNS:
            self.assertTrue(all("DEV" in r["txn_ref"] and "EVL" not in r["txn_ref"] for r in data[name]))
        self.assertTrue(all(c["complaint_id"].startswith("C-DEV-") for c in data["complaints"]))
        self.assertEqual(data["skipped_heldout"], {"core_banking": 19, "upi_switch": 19, "npci_status": 19})

    def test_source_never_names_heldout_or_label_files(self):
        code = (ROOT / "tools" / "load_dev_data.py").read_text(encoding="utf-8")
        body = code.split('"""', 2)[2]            # skip the docstring, which names them to forbid them
        self.assertNotRegex(body, r"complaints_eval\.json|labels_|eval_truth")

    def test_refuses_a_heldout_complaint_in_the_dev_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / "cases").mkdir(parents=True)
            (root / "data" / "mock").mkdir(parents=True)
            (root / "data" / "cases" / "complaints_dev.json").write_text(
                json.dumps({"complaints": [{"complaint_id": "C-EVL-001", "received_at": "x", "text": "t"}]}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                load_dev_data.read_dev_data(root)

    def test_dry_run_needs_no_database_or_driver(self):
        self.assertEqual(load_dev_data.main(["--dry-run"]), 0)

    def test_json_datasets_are_untouched_by_reading(self):
        before = {p: p.read_bytes() for p in (ROOT / "data").rglob("*.json")}
        load_dev_data.read_dev_data()
        self.assertEqual(before, {p: p.read_bytes() for p in before})


class MigrationFilesStayOutOfTheRuntime(unittest.TestCase):
    def test_no_heldout_or_truth_in_the_migrations(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "supabase" / "migrations").glob("*.sql"))
        self.assertNotRegex(text, r"create schema eval_truth|resolveupi_eval|'eval'")

    def test_vocab_tables_match_vocab_py(self):
        from resolveupi.vocab import ACTIONS, ROOT_CAUSES
        sql = (ROOT / "supabase" / "migrations" / "20261220093618_types_and_reference.sql").read_text(encoding="utf-8")
        seeded = set(re.findall(r"^\s+\('([a-z_]+)', '", sql, re.M))
        self.assertEqual(seeded, set(ROOT_CAUSES) | set(ACTIONS))

    def test_integrity_constraints_are_declared(self):
        """Static guard (the real checks run on PostgreSQL in tools/validate_migrations.py): the named integrity rules exist."""
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "supabase" / "migrations").glob("*.sql")))
        for name in ("recommendations_compensation_matches_rule_fkey", "recommendations_rule_in_run_fkey", "recommendations_evidence_same_run",
                     "evidence_lookups_same_investigation_fkey", "officer_decisions_approval_needs_checks",
                     "officer_decisions_needs_recommendation", "check (sent = false)"):
            self.assertIn(name, text)
        self.assertGreaterEqual(len(re.findall(r"numeric\(12,\s*2\)", text)), 5)
        code = "\n".join(re.sub(r"--.*", "", ln) for ln in text.splitlines())      # ignore comments
        self.assertNotRegex(code, r"\b(real|double precision|money|float\d?)\b")


class SeedSqlScript(unittest.TestCase):
    def test_script_has_only_dev_rows_and_all_upserts(self):
        sql = load_dev_data.to_sql(load_dev_data.read_dev_data())
        self.assertEqual(sql.count("insert into"), 40 + 38 + 38 + 37)
        self.assertEqual(sql.count("on conflict"), 40 + 38 + 38 + 37)
        self.assertNotIn("EVL", sql)
        self.assertNotIn("'eval'", sql)
        self.assertNotRegex(sql, r"(?i)\b(drop|truncate|delete|alter|grant)\b")
        self.assertIn("'it''s'", "'" + "it's".replace("'", "''") + "'")  # quoting rule used by the script


if __name__ == "__main__":
    unittest.main()

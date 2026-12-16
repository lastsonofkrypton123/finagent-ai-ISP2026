import json, tempfile, unittest
from pathlib import Path
from resolveupi import lookup


class LookupStatuses(unittest.TestCase):
    def test_success_returns_record_with_ids(self):
        r = lookup.lookup_core_banking("TXN2026DEV0001")
        self.assertEqual(r["status"], "success")
        self.assertTrue(r["record"]["evidence_id"] and r["record"]["source_id"])

    def test_missing_record(self):
        r = lookup.lookup_upi_switch("TXN2026DEV0003")  # absent from at least one system in the mock data
        statuses = {s: lookup.lookup_all("TXN2026DEV0003")[s]["status"] for s in lookup.SYSTEMS}
        self.assertIn("missing", statuses.values())
        self.assertIn(r["status"], ("success", "missing"))

    def test_invalid_reference(self):
        for bad in ["", "abc", "txn2026dev0001", "TXN2026DEV0001 ", "TXN2026DEV0001;DROP", None, 5, ["x"], "T" * 500,
                    "TXN2026DEV001\n", "TXN２０２６DEV0001"]:
            r = lookup.lookup_npci_status(bad)
            self.assertEqual(r["status"], "invalid_reference", repr(bad))
            self.assertIsNone(r["txn_ref"])  # never echoes untrusted input
            self.assertIsNone(r["record"])

    def test_valid_format_but_unknown_is_missing_not_invalid(self):
        self.assertEqual(lookup.lookup_core_banking("TXN2026DEV9999")["status"], "missing")

    def test_simulated_failure(self):
        r = lookup.lookup_all("TXN2026FAIL0001")
        self.assertEqual(r["upi_switch"]["status"], "simulated_failure")
        self.assertEqual(r["core_banking"]["status"], "missing")

    def test_unreadable_file_is_failure_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "core_banking.json").write_text("{not json", encoding="utf-8")
            self.assertEqual(lookup.lookup_core_banking("TXN2026DEV0001", d)["status"], "simulated_failure")
            self.assertEqual(lookup.lookup_upi_switch("TXN2026DEV0001", d)["status"], "simulated_failure")  # no file

    def test_duplicate_records_not_silently_resolved(self):
        rec = {"txn_ref": "TXN2026DEV0001", "evidence_id": "E", "source_id": "S"}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "core_banking.json").write_text(json.dumps({"records": [rec, rec]}), encoding="utf-8")
            self.assertEqual(lookup.lookup_core_banking("TXN2026DEV0001", d)["status"], "simulated_failure")

    def test_returned_record_is_a_copy(self):
        r = lookup.lookup_core_banking("TXN2026DEV0001")
        r["record"]["debit_amount"] = -1
        self.assertNotEqual(lookup.lookup_core_banking("TXN2026DEV0001")["record"]["debit_amount"], -1)


if __name__ == "__main__":
    unittest.main()

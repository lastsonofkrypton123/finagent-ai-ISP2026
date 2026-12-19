import json
import tempfile
import unittest
from pathlib import Path

from resolveupi import lookup as L
from resolveupi.lookup import MockBanking

FIXED = lambda: "2026-12-16T10:00:00+05:30"


def find_ref(system, wanted_missing_from=None):
    """A dev ref present in `system` (or absent from it when wanted_missing_from is set)."""
    data = {s: {r["txn_ref"] for r in json.loads((L.DATA_DIR / f"{s}.json").read_text(encoding="utf-8"))["records"]}
            for s in L.SYSTEMS}
    for n in range(1, 41):
        ref = f"TXN2026DEV{n:04d}"
        if wanted_missing_from is None and ref in data[system]:
            return ref
        if wanted_missing_from == system and ref not in data[system]:
            return ref
    raise AssertionError("no suitable ref in the mock data")


class FourStatuses(unittest.TestCase):
    def setUp(self):
        self.db = MockBanking(clock=FIXED)

    def test_success_returns_record_with_ids_and_timestamp(self):
        for system in L.SYSTEMS:
            r = self.db.lookup(system, find_ref(system))
            self.assertEqual(r.status, L.SUCCESS)
            self.assertEqual(r.looked_up_at, FIXED())
            self.assertEqual(r.source_id, L.SOURCE_IDS[system])
            self.assertEqual(r.evidence_id, r.record["evidence_id"])

    def test_missing(self):
        ref = find_ref("npci_status", wanted_missing_from="npci_status")
        r = self.db.npci_status(ref)
        self.assertEqual(r.status, L.MISSING)
        self.assertIsNone(r.record)
        self.assertIsNone(r.evidence_id)
        self.assertEqual(r.source_id, "SRC-NPCI")

    def test_invalid_reference(self):
        for bad in ("", "abc", "TXN2026DEV12", "txn2026dev0001", None, 123):
            self.assertEqual(self.db.core_banking(bad).status, L.INVALID_REFERENCE, bad)

    def test_well_formed_but_unknown_reference_is_missing_not_invalid(self):
        self.assertEqual(self.db.upi_switch("TXN2026DEV9999").status, L.MISSING)

    def test_simulated_failure_only_for_the_named_system_and_ref(self):
        ref = find_ref("upi_switch")
        db = MockBanking(simulated_failures=[("upi_switch", ref)], clock=FIXED)
        self.assertEqual(db.upi_switch(ref).status, L.SIMULATED_FAILURE)
        self.assertIsNone(db.upi_switch(ref).record)
        self.assertNotEqual(db.core_banking(ref).status, L.SIMULATED_FAILURE)

    def test_unknown_system_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            self.db.lookup("ledger", "TXN2026DEV0001")


class ReadOnlyAndUnreconciled(unittest.TestCase):
    def test_editing_a_returned_record_does_not_change_the_store(self):
        db = MockBanking()
        ref = find_ref("core_banking")
        db.core_banking(ref).record["debit_amount"] = -1
        self.assertNotEqual(db.core_banking(ref).record["debit_amount"], -1)

    def test_no_write_methods(self):
        public = [n for n in dir(MockBanking) if not n.startswith("_")]
        for name in public:
            for verb in ("write", "update", "set", "delete", "reverse", "refund", "transfer", "send"):
                self.assertNotIn(verb, name)

    def test_conflicting_records_are_returned_side_by_side(self):
        conflicts = 0
        db = MockBanking()
        for n in range(1, 41):
            r = db.all_systems(f"TXN2026DEV{n:04d}")
            cb, sw = r["core_banking"].record, r["upi_switch"].record
            if cb and sw and cb["debit_amount"] != sw["amount"]:
                conflicts += 1  # both kept as stored; nothing was reconciled
        self.assertGreater(conflicts, 0)

    def test_module_does_not_read_ground_truth(self):
        src = (Path(L.__file__)).read_text(encoding="utf-8")
        self.assertNotIn("eval_truth", src)

    def test_works_on_another_data_dir(self):
        with tempfile.TemporaryDirectory() as d:
            for s in L.SYSTEMS:
                recs = [{"txn_ref": "TXN2026DEV0001", "evidence_id": "EV-X", "source_id": "S"}]
                (Path(d) / f"{s}.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
            r = MockBanking(Path(d)).lookup("core_banking", "TXN2026DEV0001")
        self.assertEqual(r.evidence_id, "EV-X")


if __name__ == "__main__":
    unittest.main()

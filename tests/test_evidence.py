import json
import unittest
from pathlib import Path

from resolveupi import lookup as L
from resolveupi.evidence import build_evidence, gather_evidence
from resolveupi.lookup import LookupResult, MockBanking

ROOT = Path(__file__).resolve().parents[1]
FIXED = lambda: "2026-12-19T10:00:00+05:30"


def lr(system, lookup_status=L.SUCCESS, **record):
    rec = None
    if lookup_status == L.SUCCESS:
        rec = dict(record, evidence_id=f"EV-{system}")
    return LookupResult(system, "TXN2026DEV0001", lookup_status, FIXED(), L.SOURCE_IDS[system], rec,
                        rec["evidence_id"] if rec else None)


def full(amount_cbs=100, amount_sw=100, sw_status="SUCCESS", npci_status="SUCCESS"):
    return {"core_banking": lr("core_banking", debit_amount=amount_cbs),
            "upi_switch": lr("upi_switch", amount=amount_sw, status=sw_status),
            "npci_status": lr("npci_status", npci_status=npci_status)}


class Flags(unittest.TestCase):
    def test_consistent(self):
        ev = build_evidence("T", full())
        self.assertTrue(ev.complete_and_consistent)
        self.assertEqual(ev.present, list(L.SYSTEMS))
        self.assertEqual(ev.evidence_ids, ["EV-core_banking", "EV-upi_switch", "EV-npci_status"])

    def test_amount_conflict(self):
        ev = build_evidence("T", full(amount_sw=90))
        self.assertTrue(ev.amount_conflict)
        self.assertFalse(ev.status_conflict)
        self.assertFalse(ev.complete_and_consistent)

    def test_status_conflict(self):
        ev = build_evidence("T", full(npci_status="FAILURE"))
        self.assertTrue(ev.status_conflict)
        self.assertFalse(ev.amount_conflict)

    def test_missing_record_is_a_gap_not_a_conflict_and_has_no_evidence_id(self):
        lookups = full()
        lookups["upi_switch"] = lr("upi_switch", L.MISSING)
        ev = build_evidence("T", lookups)
        self.assertEqual(ev.unavailable, {"upi_switch": L.MISSING})
        self.assertFalse(ev.amount_conflict or ev.status_conflict)
        self.assertNotIn("EV-upi_switch", ev.evidence_ids)
        self.assertFalse(ev.complete_and_consistent)

    def test_failed_lookup_is_kept_distinct_from_missing(self):
        lookups = full()
        lookups["npci_status"] = lr("npci_status", L.SIMULATED_FAILURE)
        self.assertEqual(build_evidence("T", lookups).unavailable, {"npci_status": L.SIMULATED_FAILURE})

    def test_summary_is_deterministic_and_states_conflicts(self):
        a = build_evidence("T", full(amount_sw=90, npci_status="FAILURE"))
        self.assertEqual(a.summary, build_evidence("T", full(amount_sw=90, npci_status="FAILURE")).summary)
        text = " ".join(a.summary)
        self.assertIn("Amounts differ", text)
        self.assertIn("Statuses differ", text)

    def test_to_dict_is_json_serialisable(self):
        json.dumps(build_evidence("T", full()).to_dict())


class AgainstMockData(unittest.TestCase):
    """Evidence module over the real dev mock systems, compared with the answer key.
    The key is read here only to check the module; src/ never reads it."""

    def setUp(self):
        self.db = MockBanking(clock=FIXED)
        labels = json.loads((ROOT / "eval_truth" / "labels_dev.json").read_text(encoding="utf-8"))["labels"]
        self.labels = labels

    def test_missing_scenarios_are_flagged_on_the_right_system(self):
        seen = 0
        for lab in self.labels:
            cause = lab["root_cause"]
            if cause.startswith("undetermined_missing_"):
                system = {"core": "core_banking", "switch": "upi_switch", "npci": "npci_status"}[cause.split("_")[2]]
                ev = gather_evidence(lab["txn_ref"], self.db)
                self.assertIn(system, ev.unavailable, lab["case_id"])
                seen += 1
        self.assertGreater(seen, 0)

    def test_conflict_scenarios_are_flagged(self):
        seen = 0
        for lab in self.labels:
            ev = gather_evidence(lab["txn_ref"], self.db)
            if lab["root_cause"] == "conflicting_records_amount":
                self.assertTrue(ev.amount_conflict, lab["case_id"])
                seen += 1
            if lab["root_cause"] == "conflicting_records_status":
                self.assertTrue(ev.status_conflict, lab["case_id"])
                seen += 1
        self.assertGreater(seen, 0)

    def test_cases_the_key_says_are_clean_have_no_flags(self):
        for lab in self.labels:
            c = lab["root_cause"]
            if c.startswith("undetermined_missing_") or c.startswith("conflicting_records_"):
                continue
            ev = gather_evidence(lab["txn_ref"], self.db)
            self.assertTrue(ev.complete_and_consistent, lab["case_id"])

    def test_evidence_ids_cover_the_ids_the_key_expects_for_clean_cases(self):
        for lab in self.labels:
            c = lab["root_cause"]
            if c.startswith("undetermined_missing_") or c.startswith("conflicting_records_"):
                continue
            ev = gather_evidence(lab["txn_ref"], self.db)
            self.assertTrue(set(lab["evidence_ids"]) <= set(ev.evidence_ids), lab["case_id"])


if __name__ == "__main__":
    unittest.main()

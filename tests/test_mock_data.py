import json, unittest
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data" / "mock"
REFS = ({f"TXN2026DEV{n:04d}" for n in range(1, 41)}
        | {f"TXN2026EVL{n:04d}" for n in range(1, 21)})

def load(name):
    return json.loads((D / f"{name}.json").read_text(encoding="utf-8"))["records"]

class MockData(unittest.TestCase):
    def test_every_dev_ref_in_at_least_one_system(self):
        seen = set()
        for s in ("core_banking", "upi_switch", "npci_status"):
            seen |= {r["txn_ref"] for r in load(s)}
        self.assertEqual(seen, REFS)

    def test_refs_unique_and_valid_per_system(self):
        for s in ("core_banking", "upi_switch", "npci_status"):
            refs = [r["txn_ref"] for r in load(s)]
            self.assertEqual(len(refs), len(set(refs)))
            self.assertTrue(set(refs) <= REFS)

    def test_evidence_and_source_ids_present(self):
        for s in ("core_banking", "upi_switch", "npci_status"):
            for r in load(s):
                self.assertTrue(r["source_id"] and r["evidence_id"])

    def test_no_ground_truth_fields(self):
        banned = {"root_cause", "expected_action", "label", "ground_truth", "scenario"}
        for s in ("core_banking", "upi_switch", "npci_status"):
            for r in load(s):
                self.assertFalse(banned & set(r))

if __name__ == "__main__":
    unittest.main()

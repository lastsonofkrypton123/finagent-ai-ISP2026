import json
import re
import unittest
from collections import Counter
from pathlib import Path

from resolveupi.rules import RuleEngine

ROOT = Path(__file__).resolve().parent.parent
REF = re.compile(r"^TXN\d{4}[A-Z]{3}\d{4}$")


def load(rel, key):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))[key]


class Dataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.complaints = {s: load(f"data/cases/complaints_{s}.json", "complaints") for s in ("dev", "eval")}
        cls.labels = {s: load(f"eval_truth/labels_{s}.json", "labels") for s in ("dev", "eval")}
        cls.mock = {s: {r["txn_ref"]: r for r in load(f"data/mock/{s}.json", "records")}
                    for s in ("core_banking", "upi_switch", "npci_status")}

    def test_sizes_and_split(self):
        self.assertEqual((len(self.labels["dev"]), len(self.labels["eval"])), (40, 20))
        self.assertEqual((len(self.complaints["dev"]), len(self.complaints["eval"])), (40, 20))

    def test_group_mix_is_30_10_10_10(self):
        groups = Counter(l["group"] for s in self.labels.values() for l in s)
        self.assertEqual(groups, {"straightforward": 30, "incomplete": 10, "conflicting": 10, "ambiguous": 10})

    def test_every_case_has_a_complaint_and_label_pair(self):
        for s in ("dev", "eval"):
            self.assertEqual([c["complaint_id"] for c in self.complaints[s]],
                             [l["complaint_id"] for l in self.labels[s]])

    def test_unique_ids_and_valid_refs(self):
        refs = [l["txn_ref"] for s in self.labels.values() for l in s]
        self.assertEqual(len(refs), len(set(refs)))
        for r in refs:
            self.assertRegex(r, REF)
        ids = [c["complaint_id"] for s in self.complaints.values() for c in s]
        self.assertEqual(len(ids), len(set(ids)))

    def test_complaint_text_contains_its_reference_and_amount(self):
        for s in ("dev", "eval"):
            for c, l in zip(self.complaints[s], self.labels[s]):
                self.assertIn(l["txn_ref"], c["text"])
                self.assertRegex(c["text"], r"Rs [\d,]+")

    def test_all_three_languages_are_present(self):
        langs = {c["language_hint"] for s in self.complaints.values() for c in s}
        self.assertEqual(langs, {"en", "hi", "hinglish"})

    def test_complaints_carry_no_label_information(self):
        banned = ("scenario", "root_cause", "expected_action", "escalate", "ground")
        for s in self.complaints.values():
            for c in s:
                self.assertEqual(set(c), {"complaint_id", "received_at", "language_hint", "text"})
                for w in banned:
                    self.assertNotIn(w, c["text"])

    def test_refs_join_across_systems_as_labelled(self):
        for s in self.labels.values():
            for l in s:
                present = {n for n, recs in self.mock.items() if l["txn_ref"] in recs}
                if l["scenario"].startswith("missing_"):
                    missing = {"missing_core": "core_banking", "missing_switch": "upi_switch",
                               "missing_npci": "npci_status"}[l["scenario"]]
                    self.assertEqual(present, set(self.mock) - {missing})
                else:
                    self.assertEqual(present, set(self.mock), l["case_id"])
                got = {recs[l["txn_ref"]]["evidence_id"] for n, recs in self.mock.items() if l["txn_ref"] in recs}
                self.assertEqual(set(l["evidence_ids"]), got)

    def test_label_fields_and_escalation_consistency(self):
        for s in self.labels.values():
            for l in s:
                for f in ("root_cause", "expected_action", "escalate", "rule_id", "compensation_inr", "evidence_ids"):
                    self.assertIn(f, l)
                if l["group"] != "straightforward":
                    self.assertTrue(l["escalate"], l["case_id"])
                    self.assertIsNone(l["compensation_inr"])
                else:
                    self.assertFalse(l["escalate"], l["case_id"])
                    self.assertIsInstance(l["compensation_inr"], int)

    def test_rule_labels_carry_currency_status_and_match_the_engine(self):
        eng = RuleEngine()
        for s in self.labels.values():
            for l in s:
                if l["rule_id"]:
                    self.assertEqual(l["rule_currency_status"], eng.get(l["rule_id"])["currency_status"])
                    self.assertNotEqual(l["rule_currency_status"], "current")
                if l["scenario"] in ("reversed_late", "not_reversed"):
                    self.assertEqual(l["compensation_inr"], l["delay_days"] * 100)
                    self.assertGreater(l["compensation_inr"], 0)

    def test_ground_truth_is_not_used_by_agent_code(self):
        for path in (ROOT / "src").rglob("*.py"):
            self.assertNotIn("eval_truth", path.read_text(encoding="utf-8"), str(path))
        for path in (ROOT / "data").rglob("*.json"):
            self.assertNotIn("expected_action", path.read_text(encoding="utf-8"), str(path))

    def test_generator_output_matches_committed_files(self):
        import importlib.util
        import random
        spec = importlib.util.spec_from_file_location("gen", ROOT / "tools" / "generate_dataset.py")
        gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen)
        rng = random.Random(2026)
        dev = gen.build("dev", rng)
        self.assertEqual(json.loads(json.dumps(dev[4])), self.labels["dev"])


if __name__ == "__main__":
    unittest.main()

import unittest

from resolveupi import rules as R
from resolveupi.rules import RuleEngine


class DelayRules(unittest.TestCase):
    def setUp(self):
        self.e = RuleEngine()

    def test_transfer_on_time_means_zero_compensation(self):
        r = self.e.evaluate("failed_upi_transfer", "2026-11-03", "2026-11-04")
        self.assertEqual(r.status, R.CALCULATED)
        self.assertEqual((r.deadline_date, r.delay_days, r.amount_inr), ("2026-11-04", 0, 0))

    def test_transfer_late_pays_100_per_day(self):
        r = self.e.evaluate("failed_upi_transfer", "2026-11-03", "2026-11-09")
        self.assertEqual((r.delay_days, r.amount_inr), (5, 500))
        self.assertEqual(r.rule_id, "RBI-2019-67-UPI-TRANSFER")

    def test_merchant_payment_uses_t_plus_5(self):
        r = self.e.evaluate("failed_upi_merchant_payment", "2026-11-03", "2026-11-10")
        self.assertEqual((r.deadline_date, r.delay_days, r.amount_inr), ("2026-11-08", 2, 200))

    def test_month_boundary(self):
        r = self.e.evaluate("failed_upi_transfer", "2026-11-30", "2026-12-04")
        self.assertEqual((r.deadline_date, r.delay_days), ("2026-12-01", 3))

    def test_result_is_labelled_and_cites_source(self):
        r = self.e.evaluate("failed_upi_transfer", "2026-11-03", "2026-11-09")
        self.assertEqual(r.currency_status, "unverified")
        self.assertTrue(any("unverified" in l for l in r.labels))
        self.assertTrue(r.source_url.startswith("https://www.rbi.org.in"))

    def test_missing_inputs_go_to_human_review(self):
        r = self.e.evaluate("failed_upi_transfer", None, "2026-11-09")
        self.assertEqual(r.status, R.HUMAN_REVIEW)
        self.assertIn("missing input: transaction_date", r.reasons)
        r = self.e.evaluate("failed_upi_transfer", "2026-11-03", None)
        self.assertEqual(r.status, R.HUMAN_REVIEW)

    def test_bad_date_is_an_error_not_a_guess(self):
        with self.assertRaises(ValueError):
            self.e.evaluate("failed_upi_transfer", "03/11/2026", "2026-11-09")

    def test_transaction_before_effective_date_goes_to_review(self):
        r = self.e.evaluate("failed_upi_transfer", "2019-01-01", "2019-01-09")
        self.assertEqual(r.status, R.HUMAN_REVIEW)

    def test_unknown_category_is_no_rule(self):
        r = self.e.evaluate("chargeback_dispute", "2026-11-03", "2026-11-09")
        self.assertEqual(r.status, R.NO_RULE)
        self.assertIsNone(r.amount_inr)


class OtherRules(unittest.TestCase):
    def setUp(self):
        self.e = RuleEngine()

    def test_liability_rules_always_flag_for_human(self):
        for days in (0, 3, 4, 7):
            r = self.e.evaluate("unauthorised_transaction", "2026-11-03", reported_after_working_days=days)
            self.assertEqual(r.status, R.HUMAN_REVIEW, days)
            self.assertIsNone(r.amount_inr)
        self.assertEqual(self.e.evaluate("unauthorised_transaction", reported_after_working_days=2).rule_id,
                         "RBI-2017-15-ZERO-LIABILITY")
        self.assertEqual(self.e.evaluate("unauthorised_transaction", reported_after_working_days=5).rule_id,
                         "RBI-2017-15-LIMITED-LIABILITY")

    def test_limited_liability_flags_missing_account_type_mapping(self):
        r = self.e.evaluate("unauthorised_transaction", reported_after_working_days=5)
        self.assertTrue(any("account type" in x for x in r.reasons))

    def test_liability_after_2027_is_flagged_as_outside_rule(self):
        r = self.e.evaluate("unauthorised_transaction", "2027-02-01", reported_after_working_days=2)
        self.assertTrue(any("ends" in x for x in r.reasons))

    def test_liability_needs_a_valid_day_count(self):
        for bad in (None, -1, "3"):
            self.assertEqual(self.e.evaluate("unauthorised_transaction", reported_after_working_days=bad).status,
                             R.HUMAN_REVIEW)

    def test_after_7_days_no_rule_covers_it(self):
        r = self.e.evaluate("unauthorised_transaction", reported_after_working_days=9)
        self.assertEqual(r.status, R.HUMAN_REVIEW)
        self.assertIsNone(r.rule_id)

    def test_blocked_rule_is_never_calculated(self):
        e = RuleEngine()
        rule = e.get("RBI-2026-AMEND-SMALL-FRAUD-COMPENSATION")
        r = e._gate(rule, [], "2027-02-01", None)
        self.assertEqual(r.status, R.BLOCKED)
        self.assertIsNone(r.amount_inr)

    def test_working_day_delay_rule_is_not_guessed(self):
        e = RuleEngine()
        rule = dict(e.get("RBI-2019-67-UPI-TRANSFER"))
        rule["deadline"] = dict(rule["deadline"], day_type="working")
        r = e._gate(rule, [], "2026-11-03", "2026-11-09")
        self.assertEqual(r.status, R.HUMAN_REVIEW)

    def test_to_dict_is_json_friendly(self):
        import json
        json.dumps(self.e.evaluate("failed_upi_transfer", "2026-11-03", "2026-11-09").to_dict())


class Isolation(unittest.TestCase):
    def test_engine_does_not_read_truth_or_mock_data(self):
        src = open(R.__file__, encoding="utf-8").read()
        for word in ("eval_truth", "data/mock", "lookup"):
            self.assertNotIn(word, src.replace("lookups", ""))


if __name__ == "__main__":
    unittest.main()

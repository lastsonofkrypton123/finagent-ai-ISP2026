"""Behaviour tests for the Intake Agent, at its single seam: process_complaint.

The model call is injected, so every test supplies canned model output.
Synthetic complaints only.
"""
import unittest

from resolveupi.agents.intake import process_complaint

META = {"complaint_id": "C-1001", "received_at": "2026-12-15T10:30:00+05:30", "language_hint": "en"}
CLEAN = "My UPI payment of Rs 2,500 to Sharma Stores failed on 12 Dec but the money was deducted from my account. Ref UPI482910334455. Please help."


def field(value, quote=None):
    return {"value": value, "quote": value if quote is None else quote}


def model_output(**over):
    out = {
        "complaint_id": META["complaint_id"],
        "received_at": META["received_at"],
        "transaction_ref": None,
        "amount": None,
        "date_phrase": None,
        "claimed_category": None,
        "summary_en": "",
        "language": "English",
        "missing_fields": [],
        "multiple_transactions": False,
        "instruction_attempt": False,
    }
    out.update(over)
    return out


def clean_output():
    return model_output(
        transaction_ref=field("UPI482910334455"),
        amount=field(2500, "Rs 2,500"),
        date_phrase=field("12 Dec"),
        claimed_category=field("failed", "payment of Rs 2,500 to Sharma Stores failed"),
        summary_en="Customer says a Rs 2,500 payment to Sharma Stores failed on 12 Dec and the money was deducted.",
    )


def fake_model(*outputs):
    """A model call that returns the given outputs in order and counts its calls."""
    calls = []

    def call(complaint, metadata):
        calls.append(1)
        return outputs[min(len(calls), len(outputs)) - 1]

    call.calls = calls
    return call


class CleanComplaint(unittest.TestCase):
    def test_clean_complaint_becomes_an_accepted_claim(self):
        model = fake_model(clean_output())
        result = process_complaint(CLEAN, META, model)

        self.assertEqual(result.status, "to_evidence")
        self.assertEqual(result.claim["transaction_ref"]["value"], "UPI482910334455")
        self.assertEqual(result.claim["amount"]["quote"], "Rs 2,500")
        self.assertEqual(result.claim["complaint_id"], "C-1001")
        self.assertEqual(result.claim["received_at"], "2026-12-15T10:30:00+05:30")
        self.assertEqual(result.attempts, 1)
        self.assertTrue(result.log)
        self.assertEqual(len(model.calls), 1)


HINGLISH_NO_AMOUNT = "Paisa kat gaya lekin merchant ko nahi mila. Ref UPI330011224455."
META2 = {"complaint_id": "C-1003", "received_at": "2026-12-15T10:30:00+05:30", "language_hint": "hi"}


def invented_amount_output():
    return model_output(
        complaint_id="C-1003",
        transaction_ref=field("UPI330011224455"),
        amount=field(5000, "I paid Rs 5,000"),
        claimed_category=field("wrongly_debited", "Paisa kat gaya"),
        summary_en="Customer was debited Rs 5,000.",
        missing_fields=["date_phrase"],
    )


def honest_output():
    return model_output(
        complaint_id="C-1003",
        transaction_ref=field("UPI330011224455"),
        claimed_category=field("wrongly_debited", "Paisa kat gaya lekin merchant ko nahi mila"),
        summary_en="Customer says money was debited but the merchant did not receive it.",
        missing_fields=["amount", "date_phrase"],
    )


class QuoteCheckAndRetry(unittest.TestCase):
    def test_invented_quote_is_retried_once_and_an_honest_second_answer_passes(self):
        model = fake_model(invented_amount_output(), honest_output())
        result = process_complaint(HINGLISH_NO_AMOUNT, META2, model)

        self.assertEqual(result.status, "to_evidence")
        self.assertEqual(result.attempts, 2)
        self.assertIsNone(result.claim["amount"])
        self.assertEqual(len(model.calls), 2)
        self.assertTrue(any("failed" in line.lower() for line in result.log))

    def test_two_failures_go_to_human_review_with_a_reason_and_no_claim(self):
        model = fake_model(invented_amount_output(), invented_amount_output())
        result = process_complaint(HINGLISH_NO_AMOUNT, META2, model)

        self.assertEqual(result.status, "human_review")
        self.assertIsNone(result.claim)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(len(model.calls), 2)
        self.assertTrue(any("twice" in r.lower() for r in result.reasons))


class UntrustworthyOutputs(unittest.TestCase):
    def bad_outputs(self):
        def changed(**over):
            out = clean_output()
            out.update(over)
            return out

        return {
            "complaint id altered": changed(complaint_id="C-9999"),
            "received time altered": changed(received_at="2026-12-12T09:00:00+05:30"),
            "reference not inside its quote": changed(transaction_ref=field("UPI482910334455", "Sharma Stores")),
            "category not allowed": changed(claimed_category=field("refund_due", "payment of Rs 2,500 to Sharma Stores failed")),
            "value without a quote": changed(amount={"value": 2500, "quote": None}),
            "summary missing": changed(summary_en=""),
            "summary states a cause": changed(summary_en="Payment is pending at the bank's end due to NPCI delay."),
            "summary recommends an action": changed(summary_en="The refund should be approved."),
            "not a mapping at all": None,
        }

    def test_each_untrustworthy_output_is_rejected_and_retried_once(self):
        for name, bad in self.bad_outputs().items():
            with self.subTest(name):
                model = fake_model(bad, clean_output())
                result = process_complaint(CLEAN, META, model)
                self.assertEqual(result.attempts, 2)
                self.assertEqual(result.status, "to_evidence")
                self.assertTrue(any("failed" in line.lower() for line in result.log))

    def test_a_wrong_value_with_a_real_quote_still_passes_the_check(self):
        # Known limit, by design: only scoring against labels can catch this.
        complaint = "I paid Rs 2,000 to the electricity board and it failed. Separately Rs 500 was debited for a sim recharge that worked. Ref UPI900100200300."
        wrong = model_output(
            transaction_ref=field("UPI900100200300"),
            amount=field(500, "Rs 500"),
            claimed_category=field("failed", "it failed"),
            summary_en="Customer says a Rs 500 payment failed.",
            missing_fields=["date_phrase"],
        )
        result = process_complaint(complaint, META, fake_model(wrong))
        self.assertEqual(result.status, "to_evidence")
        self.assertEqual(result.attempts, 1)


if __name__ == "__main__":
    unittest.main()

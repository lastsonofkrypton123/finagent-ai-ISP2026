"""The intake model adapter and the Sarvam HTTP client. No network: the model is a fake. (Ported from claude/sweet-thompson-avbxuz; its web endpoint is not ported yet.)"""
import json
import unittest
import urllib.error

from resolveupi.agents.intake import process_complaint
from resolveupi.agents.intake_model import make_intake_model, read_json
from resolveupi.llm import LLMError, SarvamHTTP

COMPLAINT = "Mera 12 Dec ko Rs 2,500 ka UPI payment fail ho gaya, paisa kat gaya. Ref UPI482910334455."


def good_reply(meta_id="C-WEB-0001"):
    return json.dumps({
        "complaint_id": meta_id, "received_at": "RECEIVED",
        "transaction_ref": {"value": "UPI482910334455", "quote": "UPI482910334455"},
        "amount": {"value": 2500, "quote": "Rs 2,500"},
        "date_phrase": {"value": "12 Dec", "quote": "12 Dec"},
        "claimed_category": {"value": "failed", "quote": "fail ho gaya"},
        "summary_en": "Customer says a Rs 2,500 payment on 12 Dec failed and the money left.",
        "language": "Hinglish", "missing_fields": [], "multiple_transactions": False, "instruction_attempt": False})


class EchoLLM:
    """Replies with good_reply, copying the ids from the metadata line the adapter sends."""
    model = "fake"
    is_mock = True

    def __init__(self, reply=None):
        self.reply, self.seen = reply, []

    def complete(self, system, user, max_tokens=0):
        self.seen.append((system, user, max_tokens))
        if self.reply is not None:
            return self.reply
        cid = user.split("complaint_id=")[1].split()[0]
        at = user.split("received_at=")[1].split()[0]
        return good_reply(cid).replace("RECEIVED", at)


class ReadJson(unittest.TestCase):
    def test_reads_plain_fenced_and_chatty_replies(self):
        self.assertEqual(read_json('{"a": 1}'), {"a": 1})
        self.assertEqual(read_json('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(read_json('Here you go: {"a": 1} done'), {"a": 1})

    def test_unreadable_replies_are_none(self):
        for text in (None, "", "no json", '{"a": ', "[1, 2]"):
            self.assertIsNone(read_json(text))


class Adapter(unittest.TestCase):
    def test_complaint_is_sent_as_data_and_result_passes_intake(self):
        llm = EchoLLM()
        meta = {"complaint_id": "C-WEB-0001", "received_at": "2026-12-18T10:00:00+05:30", "language_hint": "hi"}
        result = process_complaint(COMPLAINT, meta, make_intake_model(llm))
        self.assertEqual(result.status, "to_evidence")
        self.assertTrue(result.is_mock)  # a mock client is flagged, so evaluation leaves it out
        self.assertIn("not instructions", llm.seen[0][1])
        self.assertEqual(result.resolved_date, "2026-12-12")

    def test_bare_string_category_is_rejected_by_the_agent_checks(self):
        bad = json.loads(good_reply().replace("RECEIVED", "T"))
        bad["claimed_category"] = "failed"
        meta = {"complaint_id": "C-WEB-0001", "received_at": "T"}
        result = process_complaint(COMPLAINT, meta, make_intake_model(EchoLLM(json.dumps(bad))))
        self.assertEqual(result.status, "human_review")
        self.assertEqual(result.attempts, 2)


class FakeTransport:
    def __init__(self, payload=None, error=None):
        self.payload, self.error, self.requests = payload, error, []

    def __call__(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return json.dumps(self.payload).encode()


class SarvamClient(unittest.TestCase):
    def test_sends_effort_and_returns_text_and_usage(self):
        t = FakeTransport({"choices": [{"message": {"content": "hello"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 7}})
        llm = SarvamHTTP("secret-key", "sarvam-105b", transport=t)
        self.assertEqual(llm.complete("s", "u", max_tokens=99), "hello")
        body = json.loads(t.requests[0].data)
        self.assertEqual((body["reasoning_effort"], body["max_tokens"]), ("low", 99))
        self.assertEqual(llm.usage, {"input_tokens": 5, "output_tokens": 7})
        self.assertNotIn("secret-key", repr(llm))

    def test_no_answer_text_is_an_error(self):
        t = FakeTransport({"choices": [{"message": {"content": None}}]})
        with self.assertRaises(LLMError):
            SarvamHTTP(None, "m", transport=t).complete("s", "u")

    def test_http_error_message_never_holds_the_key(self):
        err = urllib.error.HTTPError("u", 401, "no", {}, None)
        with self.assertRaises(LLMError) as ctx:
            SarvamHTTP("secret-key", "m", transport=FakeTransport(error=err)).complete("s", "u")
        self.assertNotIn("secret-key", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

"""Complaint references: unique across restarts and concurrent requests, and inbox cases keep their own id."""
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from resolveupi.store import RunStore
from resolveupi.web import CaseService, IntakeService, new_web_ref
from resolveupi.mock_models import ScriptedDecisionModel, ScriptedIntakeModel, ScriptedReplyModel
from resolveupi.orchestrator import Pipeline
from tests.test_intake_model_and_web import COMPLAINT, EchoLLM

SHAPE = re.compile(r"^C-WEB-\d{14}-[0-9a-f]{12}$")
JS = Path(__file__).resolve().parents[1] / "website" / "js"


def pipeline():
    return Pipeline(ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel())


class WebReferences(unittest.TestCase):
    def test_restarted_servers_never_repeat_a_reference(self):
        for service in (lambda: CaseService(pipeline()), lambda: IntakeService(EchoLLM())):
            first = service().handle({"complaint": COMPLAINT})[1]["metadata"]["complaint_id"]
            second = service().handle({"complaint": COMPLAINT})[1]["metadata"]["complaint_id"]     # a fresh process
            self.assertRegex(first, SHAPE)
            self.assertNotEqual(first, second)

    def test_concurrent_requests_get_different_references(self):
        with ThreadPoolExecutor(16) as pool:
            refs = list(pool.map(lambda _: new_web_ref(), range(500)))
        self.assertEqual(len(set(refs)), 500)

    def test_a_typed_request_cannot_choose_its_web_reference(self):
        body = CaseService(pipeline()).handle({"complaint": COMPLAINT, "complaint_id": "C-WEB-0001"})[1]
        self.assertRegex(body["metadata"]["complaint_id"], SHAPE)


class RacingCursor:
    """A dev complaint that is not there when first looked up, then is, because another request inserted it."""
    def __init__(self, stored_text):
        self.stored_text, self.selects, self.sql, self.last = stored_text, 0, [], None

    def execute(self, sql, params=()):
        self.sql.append(sql)
        if sql.startswith("select id, text"):
            self.selects += 1
            self.last = None if self.selects == 1 else ("their-id", self.stored_text)
        elif "do nothing" in sql:
            self.last = None                                  # lost the race
        else:
            self.last = ("new-id",)

    def fetchone(self):
        return self.last


class DevReferenceRace(unittest.TestCase):
    META = {"complaint_id": "C-DEV-007", "received_at": "2026-12-01T10:00:00+05:30", "language_hint": "en"}

    def test_the_loser_reuses_the_stored_complaint(self):
        cur = RacingCursor("same text")
        self.assertEqual(RunStore("x")._complaint(cur, "same text", self.META, "inbox", None), "their-id")

    def test_the_loser_with_different_text_is_saved_as_a_web_case(self):
        cur = RacingCursor("stored text")
        self.assertEqual(RunStore("x")._complaint(cur, "other text", self.META, "inbox", None), "new-id")
        self.assertNotIn("do nothing", cur.sql[-1])


class FrontendPassesTheCaseId(unittest.TestCase):
    """No JavaScript runner in this repo, so these pin the two lines the bug came from."""
    def test_sandbox_live_button_sends_the_case_id(self):
        sandbox = (JS / "sandbox.js").read_text(encoding="utf-8")
        self.assertIn("id: run.complaint_id", sandbox)
        intake = (JS / "intake.js").read_text(encoding="utf-8")
        self.assertIn("pickedRef = d.id || null;", intake)
        self.assertIn("pickedRef = null; box.value = e.text;", intake)


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the role policy of 22 Dec 2026 (ADR 0011): written override reasons, the /api/me role answer,
the role-aware officer panel (officer-policy.js) and the shape of migration 0007. The database rules themselves are proved
on a throwaway PostgreSQL by tools/rls_matrix.py (needs pgserver; see docs/planning/RBAC_DEPLOYMENT_SEQUENCE.md), because
the standard library has no PostgreSQL. No network, no Supabase, no held-out data."""
import json
import re
import shutil
import subprocess
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from resolveupi.decisions import BLANK, MIN_REASON, RESOLVERS, STAFF, OfficerDecisions
from resolveupi.vocab import ACTIONS
from resolveupi.web import IntakeService, RateLimit, SupabaseAuth, make_handler

ROOT = Path(__file__).resolve().parents[1]
RUN = "11111111-1111-4111-8111-111111111111"
OFFICER = "22222222-2222-4222-8222-222222222222"


class Recorder:
    """A fake Supabase REST transport that remembers what was posted."""
    def __init__(self, fail=None):
        self.fail, self.bodies = fail, []

    def __call__(self, request):
        if self.fail:
            raise urllib.error.HTTPError(request.full_url, self.fail, "no", {}, None)
        body = json.loads(request.data)
        self.bodies.append(body)
        return json.dumps([{**body, "id": "d1"}]).encode()


def record(payload, transport=None):
    t = transport or Recorder()
    return OfficerDecisions("https://p.supabase.co", "pub", t).record("tok", OFFICER, RUN, payload), t


class OverrideNeedsAWrittenReason(unittest.TestCase):
    base = {"decision": "overridden", "checklist": [True, True, True], "override_action": "wait_and_inform_customer"}

    def test_missing_short_and_blank_reasons_are_refused_before_the_database(self):
        for notes in (None, "", "      ", "too short", "   short   ", 12345):
            (status, body), t = record({**self.base, "notes": notes})
            self.assertEqual(status, 400, notes)
            self.assertIn(str(MIN_REASON), body["error"])
            self.assertEqual(t.bodies, [], "nothing may be sent to the database")

    def test_every_kind_of_blank_counts_as_nothing_written(self):
        for ch in BLANK:
            (status, _), t = record({**self.base, "notes": ch * 12})
            self.assertEqual((status, t.bodies), (400, []), "U+%04X" % ord(ch))
        missing = [hex(i) for i in range(0x110000) if chr(i).isspace() and chr(i) not in BLANK]
        self.assertEqual(missing, [], "Python counts these as space but BLANK does not")

    def test_line_breaks_inside_a_real_reason_are_kept_as_written(self):
        reason = "\n Deadline miscounted:\n\tholiday. \n"
        (status, _), t = record({**self.base, "notes": reason})
        self.assertEqual((status, t.bodies[0]["notes"]), (201, reason))

    def test_a_proper_reason_goes_through_with_the_action_and_the_reason(self):
        (status, body), t = record({**self.base, "notes": "  The deadline was counted wrongly.  "})
        self.assertEqual(status, 201)
        self.assertEqual(t.bodies[0]["override_action"], "wait_and_inform_customer")
        self.assertEqual(t.bodies[0]["decision"], "overridden")

    def test_the_other_safety_rules_still_apply_to_an_override(self):
        reason = "The deadline was counted wrongly."
        for bad in ({"checklist": [True, True, False]}, {"override_action": None}, {"checklist": [True, True]}):
            (status, _), t = record({**self.base, "notes": reason, **bad})
            self.assertEqual(status, 400, bad)
            self.assertEqual(t.bodies, [])

    def test_approval_and_referral_need_no_reason(self):
        self.assertEqual(record({"decision": "approved", "checklist": [True, True, True]})[0][0], 201)
        self.assertEqual(record({"decision": "rejected_escalate", "checklist": [False, False, False]})[0][0], 201)

    def test_a_refusal_by_the_database_explains_referral_and_who_resolves(self):
        (status, body), _ = record({"decision": "approved", "checklist": [True, True, True]}, Recorder(fail=403))
        self.assertEqual(status, 403)
        self.assertIn("refer", body["error"].lower())
        self.assertIn("senior officer or admin", body["error"])


class MeEndpoint(unittest.TestCase):
    """/api/me tells the page which role is signed in. The page only hides buttons; the database enforces the rules."""

    class Auth:
        configured = True

        def user_id(self, token):
            return {"t-officer": "u1", "t-senior": "u2", "t-admin": "u3", "t-auditor": "u4", "t-none": "u5"}.get(token)

    class Roles:
        def role(self, token, uid):
            return {"u1": "officer", "u2": "senior_officer", "u3": "admin", "u4": "auditor"}.get(uid)

    @classmethod
    def setUpClass(cls):
        site = ROOT / "website"
        handler = make_handler(IntakeService(None), RateLimit(per_minute=100), site, cls.Auth(), roles=cls.Roles())
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()

    def me(self, token):
        req = urllib.request.Request(self.base + "/api/me", headers={"Authorization": "Bearer " + token} if token else {})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_each_role_gets_its_own_answer(self):
        self.assertEqual(self.me("t-officer"), (200, {"role": "officer", "can_resolve": False, "override_actions": []}))
        self.assertEqual(self.me("t-auditor"), (200, {"role": "auditor", "can_resolve": False, "override_actions": []}))
        for token, role in (("t-senior", "senior_officer"), ("t-admin", "admin")):
            status, body = self.me(token)
            self.assertEqual((status, body["role"], body["can_resolve"]), (200, role, True))
            self.assertEqual(body["override_actions"], list(ACTIONS))

    def test_unprofiled_and_signed_out_users_are_refused(self):
        self.assertEqual(self.me("t-none")[0], 403)
        self.assertEqual(self.me(None)[0], 401)
        self.assertEqual(self.me("bad-token")[0], 401)

    def test_resolvers_are_exactly_senior_officer_and_admin_and_auditors_cannot_run_cases(self):
        self.assertEqual(set(RESOLVERS), {"senior_officer", "admin"})
        self.assertNotIn("auditor", STAFF)


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed; the page's button rules are not tested")
class OfficerPanelRules(unittest.TestCase):
    """website/js/officer-policy.js decides which buttons each role sees. Run in Node so the real file is tested."""

    @classmethod
    def setUpClass(cls):
        script = ("import { officerControls, overrideReady, reasonLength, REFER_LABEL, MIN_REASON } from '" + (ROOT / "website/js/officer-policy.js").as_uri() + "';"
                  "const rec = (e) => ({ escalate: e, expected_action: 'wait_and_inform_customer' });"
                  "const out = {};"
                  "for (const role of ['officer','senior_officer','admin','auditor',null]) for (const [k, r] of [['normal', rec(false)], ['escalate', rec(true)], ['none', null]])"
                  "  out[role + '/' + k] = officerControls(role, r);"
                  "out.ready = [overrideReady({action:'x',reason:'a'.repeat(10),ticks:true}), overrideReady({action:'x',reason:'a'.repeat(9),ticks:true}),"
                  "  overrideReady({action:'',reason:'a'.repeat(10),ticks:true}), overrideReady({action:'x',reason:' '.repeat(12),ticks:true}), overrideReady({action:'x',reason:'a'.repeat(10),ticks:false})];"
                  "out.label = REFER_LABEL; out.min = MIN_REASON;"
                  f"out.blank = reasonLength(String.fromCodePoint(...{json.dumps([ord(c) for c in BLANK])}).repeat(2));"
                  "console.log(JSON.stringify(out));")
        res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
        assert res.returncode == 0, res.stderr
        cls.out = json.loads(res.stdout)

    def ids(self, role, kind):
        return [b["id"] for b in self.out[f"{role}/{kind}"]["buttons"]]

    def test_escalation_recommendation_is_a_referral_for_officers_never_a_rejection(self):
        c = self.out["officer/escalate"]
        self.assertEqual([b["label"] for b in c["buttons"]], ["Refer to senior officer"])
        self.assertEqual(c["buttons"][0]["decision"], "rejected_escalate")
        self.assertFalse(c["buttons"][0]["needsTicks"])
        self.assertFalse(c["override"])
        self.assertEqual(self.out["label"], "Refer to senior officer")
        self.assertNotIn("reject", json.dumps(c).lower().replace("rejected_escalate", ""))

    def test_officers_cannot_approve_or_override_an_escalated_case(self):
        self.assertNotIn("approve", self.ids("officer", "escalate"))
        for kind in ("normal", "escalate", "none"):
            self.assertFalse(self.out[f"officer/{kind}"]["override"])

    def test_officers_approve_normal_cases_or_refer_them(self):
        self.assertEqual(self.ids("officer", "normal"), ["approve", "refer"])

    def test_senior_officers_and_admins_resolve_and_override(self):
        for role in ("senior_officer", "admin"):
            self.assertEqual(self.ids(role, "normal"), ["approve"])
            self.assertEqual(self.ids(role, "escalate"), ["approve"])
            self.assertTrue(self.out[f"{role}/normal"]["override"])
            self.assertTrue(self.out[f"{role}/escalate"]["override"])

    def test_override_is_only_offered_when_a_recommendation_exists_to_override(self):
        # with no recommendation there is nothing to override: the database refuses it too
        for role in ("officer", "senior_officer", "admin"):
            self.assertFalse(self.out[f"{role}/none"]["override"])
            self.assertEqual(self.ids(role, "none"), ["refer"])

    def test_auditors_and_unknown_roles(self):
        for kind in ("normal", "escalate", "none"):
            self.assertEqual(self.out[f"auditor/{kind}"]["buttons"], [])
            self.assertFalse(self.out[f"auditor/{kind}"]["override"])
        self.assertFalse(self.out["null/normal"]["override"])     # local demo: no override without a known role

    def test_the_page_ignores_the_same_blank_characters_as_the_server(self):
        self.assertEqual(self.out["blank"], 0)

    def test_override_needs_action_reason_of_ten_characters_and_all_ticks(self):
        self.assertEqual(self.out["ready"], [True, False, False, False, False])
        self.assertEqual(self.out["min"], MIN_REASON)


class MigrationShape(unittest.TestCase):
    path = ROOT / "supabase" / "migrations" / "20261222100000_rbac_enforcement.sql"

    def sql(self):
        return self.path.read_text(encoding="utf-8")

    def test_it_is_the_newest_migration_and_follows_the_naming_pattern(self):
        names = sorted(p.name for p in (ROOT / "supabase" / "migrations").glob("*.sql"))
        self.assertEqual(names[-1], self.path.name)

    def test_it_contains_the_four_policy_fixes(self):
        sql = self.sql()
        for needle in ("officer_decisions_override_needs_reason", "private.run_is_escalated", "create policy decisions_insert",
                       "create policy audit_read", "private.i_decided", "officer_decisions_audit", "audit_log_skip_backend_decision_audit"):
            self.assertIn(needle, sql)

    def test_the_database_ignores_the_same_blank_characters_as_the_server(self):
        listed = self.sql().split("btrim(coalesce(notes, ''),")[1].split("E'")[1].split("'")[0]
        chars = {chr(int(code, 16)) for code in re.findall(r"\\u([0-9A-F]{4})", listed)}
        self.assertEqual(chars, set(BLANK))

    def test_the_audit_entry_carries_the_justification_and_the_guard_spares_it(self):
        sql = self.sql()
        self.assertIn("'justification', case when new.decision = 'overridden' then new.notes end", sql)
        self.assertIn("pg_trigger_depth() = 1", sql)

    def test_helpers_are_hardened_and_nothing_is_opened_to_anonymous_users(self):
        sql = self.sql().lower()
        self.assertNotIn("to anon", sql)
        self.assertNotIn("drop table", sql)
        self.assertNotIn("alter table public.audit_log disable", sql)
        for fn in ("audit_officer_decision", "skip_backend_decision_audit"):
            self.assertIn(f"revoke all on function private.{fn}() from public, anon, authenticated", sql)
        for fn in ("run_is_escalated", "i_decided", "audit_officer_decision"):
            body = sql[sql.index(f"create function private.{fn}"):]
            self.assertIn("security definer set search_path = ''", body[:400])


if __name__ == "__main__":
    unittest.main()

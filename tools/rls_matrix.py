"""Role-based access matrix on a THROWAWAY PostgreSQL. Never touches Supabase, never reads the held-out data.

    <venv>/python tools/rls_matrix.py --dir <empty temp folder outside the repo> [--before] [--report out.md] [--json out.json]

Needs pgserver and "psycopg[binary]" in a throwaway virtual environment (ADR 0010). It applies supabase/migrations to a private
server (with the test-only Supabase shim), seeds invented personas, runs every cell of the matrix in a transaction that is rolled
back, and compares what the system DOES with what the owner's policy says it SHOULD do:

  MATCH       observed == desired
  GAP         observed != desired, but observed is what the audit predicted for the current system (a known difference)
  UNEXPECTED  observed is neither: the audit was wrong, or the system changed; needs a look
  INFO        no desired policy yet; the behaviour is recorded

Default: every migration is applied, so the policy of ADR 0011 must hold: exit code 0 only if every cell is MATCH or INFO.
--before leaves out the RBAC migration (20261222100000_rbac_enforcement) to reproduce the behaviour of the live database before it:
exit code 0 when nothing is UNEXPECTED (the known gaps show as GAP).
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DB = ROOT / "docs" / "design" / "database"
RBAC_MIGRATION = "rbac_enforcement"

ROLES = ["unprofiled", "inactive", "officer", "senior", "auditor", "admin"]
NOTES = "Customer was told the wrong deadline; correcting the action."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--report", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    import pgserver
    import psycopg
    from psycopg import errors

    server = pgserver.get_server(Path(args.dir), cleanup_mode="delete")
    uri = server.get_uri()
    admin = psycopg.connect(uri, autocommit=True)

    def ex(sql, params=None):
        with admin.cursor() as c:
            c.execute(sql, params)
            return c.fetchall() if c.description else None

    version = ex("show server_version")[0][0]
    ex((DB / "test_support" / "supabase_shim.sql").read_text(encoding="utf-8"))
    for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
        if args.before and RBAC_MIGRATION in f.name:
            continue
        ex(f.read_text(encoding="utf-8"))
    # a stand-in for the backend login (a member of resolveupi_agent, like the real resolveupi_backend)
    ex("create role test_backend login; grant resolveupi_agent to test_backend")

    # ---- invented seed: no dev data, no held-out data, nothing from the real project
    ids = {n: ex("insert into auth.users (email) values (%s) returning id::text", (n + "@test.invalid",))[0][0]
           for n in ("unprofiled", "inactive", "officer", "officer2", "senior", "auditor", "admin")}
    for name, role, active in (("admin", "admin", True), ("officer", "officer", True), ("officer2", "officer", True),
                               ("senior", "senior_officer", True), ("auditor", "auditor", True), ("inactive", "officer", False)):
        ex("insert into public.officer_profiles (id, full_name, role, active) values (%s,%s,%s,%s)", (ids[name], "TEST " + name, role, active))
    cids = [ex("insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel) values (%s,'web',now(),'Invented complaint for the access matrix.','typed') returning id::text", (f"C-RBAC-{i}",))[0][0] for i in range(5)]
    runs = {}
    for key, cid, status in (("normal", cids[0], "recommendation"), ("escalate", cids[1], "recommendation"),
                             ("norec", cids[2], "human_review"), ("escalated_by_officer", cids[3], "recommendation"), ("audited", cids[4], "recommendation")):
        runs[key] = ex("insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent',%s,true) returning id::text", (cid, status))[0][0]
    for key, esc in (("normal", False), ("escalate", True), ("escalated_by_officer", False), ("audited", False)):
        ex("insert into public.recommendations (run_id, root_cause, expected_action, escalate) values (%s,'transaction_successful','explain_to_customer_no_refund',%s)", (runs[key], esc))
    ex("insert into public.evidence_bundles (run_id, txn_ref, agree, needs_human) values (%s,'TXN-RBAC-1',true,false)", (runs["normal"],))
    # decisions and audit rows that already exist
    ex("insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,'approved','[true,true,true]')", (runs["normal"], ids["officer"]))
    ex("insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,'rejected_escalate','[false,false,false]')", (runs["escalated_by_officer"], ids["officer2"]))
    # Audit rows (A1..A5). Names start with rbac_test_ so the matrix counts only these (profile changes add rows of their own).
    ex("delete from public.audit_log where false")  # (no-op: the log is append-only; shown to make clear nothing is removed)
    for actor, actor_id, run, action in (("officer", ids["officer"], runs["normal"], "rbac_test_A1_own"),
                                         ("officer", ids["officer2"], runs["normal"], "rbac_test_A2_other_actor_on_my_case"),
                                         ("officer", ids["officer2"], runs["escalate"], "rbac_test_A3_unrelated"),
                                         ("system", None, None, "rbac_test_A4_global"),
                                         ("officer", ids["senior"], runs["escalate"], "rbac_test_A5_senior_own")):
        ex("insert into public.audit_log (actor_kind, actor_id, action, run_id) values (%s,%s,%s,%s)", (actor, actor_id, action, run))

    results = []

    def attempt(uid_key, sql, params=None, kind="write", setup=None, after=None):
        """One statement as `authenticated` with the persona's JWT subject, in a transaction that is always rolled back."""
        conn = psycopg.connect(uri, autocommit=False)
        try:
            with conn.cursor() as c:
                for s in setup or []:
                    c.execute(s)
                c.execute("set local role authenticated")
                c.execute("select set_config('request.jwt.claim.sub', %s, true)", (ids.get(uid_key) or "",))
                try:
                    c.execute(sql, params)
                except errors.InsufficientPrivilege:
                    return "N"
                except (errors.CheckViolation, errors.ForeignKeyViolation, errors.RaiseException, errors.UniqueViolation):
                    return "N"
                if kind == "read":
                    return len(c.fetchall())
                if c.rowcount == 0:
                    return "N"
                if after:
                    c.execute("reset role")
                    c.execute(after[0], after[1])
                    return "Y" if c.fetchone()[0] >= 1 else "N (done, but not audited by the database)"
                return "Y"
        finally:
            conn.rollback()
            conn.close()

    def cell(fn, desc, role, current, desired, sql, params=None, **kw):
        """current = what the audit predicted for today's system; desired = the owner's policy (None = no policy yet)."""
        observed = attempt(role, sql, params, **kw)
        if desired is None:
            status = "INFO"
        elif observed == desired:
            status = "MATCH"
        elif observed == current:
            status = "GAP"
        else:
            status = "UNEXPECTED"
        results.append({"fn": fn, "desc": desc, "role": role, "observed": str(observed), "current_expected": str(current),
                        "desired": str(desired), "status": status})

    # Per-role expectations are written as dicts: role -> (current, desired). Missing role = same as "default".
    def matrix(fn, desc, sql_for, table, **kw):
        for role in ROLES:
            cur, des = table[role]
            sql, params = sql_for(role)
            cell(fn, desc, role, cur, des, sql, params, **kw)

    dec = ("insert into public.officer_decisions (run_id, officer_id, decision, checklist, override_action, notes) "
           "values (%s,%s,%s,%s::jsonb,%s,%s)")
    ALL, T = "[true,true,true]", "[true,true,true]"

    def decide(run, decision, checklist=ALL, override=None, notes=None, as_other=None):
        return lambda role: (dec, (runs[run], ids[as_other or role] if (as_other or role) in ids else ids["officer"], decision, checklist, override, notes))

    Y, N = "Y", "N"
    staff_y = {"unprofiled": (N, N), "inactive": (N, N), "officer": (Y, Y), "senior": (Y, Y), "auditor": (N, N), "admin": (Y, Y)}

    # ===== A. Reading stored data (policy 1: auditors may read complaints, investigations and evidence)
    for fn, table, desc in (("R1", "complaints", "read complaints"), ("R2", "pipeline_runs", "read investigations"),
                            ("R3", "recommendations", "read recommendations"), ("R4", "evidence_bundles", "read evidence")):
        for role in ROLES:
            reads = role in ("officer", "senior", "auditor", "admin")
            n_expected = ex(f"select count(*) from public.{table}")[0][0] if reads else 0
            cell(fn, desc, role, n_expected, n_expected, f"select * from public.{table}", kind="read")

    # ===== B. Decisions (policy 2 admins may approve/override; policy 4 escalation; policy 5 override rules)
    matrix("D1", "approve a normal case", decide("normal", "approved"), staff_y)
    matrix("D2", "reject and escalate (initiate an escalation)", decide("normal", "rejected_escalate", "[false,false,false]"), staff_y)
    matrix("D3", "approve a case the recommendation says to escalate (final resolution)", decide("escalate", "approved"),
           {"unprofiled": (N, N), "inactive": (N, N), "officer": (Y, N), "senior": (Y, Y), "auditor": (N, N), "admin": (Y, Y)})
    matrix("D4", "reject-and-escalate a case the recommendation says to escalate (accept the escalation)", decide("escalate", "rejected_escalate", "[false,false,false]"), staff_y)
    matrix("D5", "approve a case an officer already escalated (final resolution)", decide("escalated_by_officer", "approved"),
           {"unprofiled": (N, N), "inactive": (N, N), "officer": (Y, N), "senior": (Y, Y), "auditor": (N, N), "admin": (Y, Y)})
    ov_ok = {"unprofiled": (N, N), "inactive": (N, N), "officer": (N, N), "senior": (Y, Y), "auditor": (N, N), "admin": (Y, Y)}
    matrix("D6", "override with a written justification", decide("normal", "overridden", override="wait_and_inform_customer", notes=NOTES), ov_ok)
    ov_no_reason = {"unprofiled": (N, N), "inactive": (N, N), "officer": (N, N), "senior": (Y, N), "auditor": (N, N), "admin": (Y, N)}
    matrix("D7", "override with NO justification", decide("normal", "overridden", override="wait_and_inform_customer", notes=None), ov_no_reason)
    matrix("D8", "override with a blank justification (spaces)", decide("normal", "overridden", override="wait_and_inform_customer", notes="      "), ov_no_reason)
    safety = {"unprofiled": (N, N), "inactive": (N, N), "officer": (N, N), "senior": (N, N), "auditor": (N, N), "admin": (N, N)}
    matrix("S1", "override with fewer than three ticks (safety constraint)", decide("normal", "overridden", "[true,true,false]", "wait_and_inform_customer", NOTES), safety)
    matrix("S2", "override to an action that is not in the allowed list", decide("normal", "overridden", override="refund_everything_now", notes=NOTES), safety)
    matrix("S3", "override on a run that has no recommendation", decide("norec", "overridden", override="wait_and_inform_customer", notes=NOTES), safety)
    matrix("S4", "approve with fewer than three ticks", decide("normal", "approved", "[true,false,true]"), safety)
    matrix("S5", "approve on a run that has no recommendation", decide("norec", "approved"), safety)
    # officer2 is a different real officer, so a decision written in officer2's name must be refused for every persona
    matrix("S6", "record a decision in someone else's name", decide("normal", "approved", as_other="officer2"), {r: (N, N) for r in ROLES})

    # ===== C. Audit trail
    audit_rows = "select * from public.audit_log where action like 'rbac_test_%'"
    for role, cur, des in (("unprofiled", 0, 0), ("inactive", 0, 0), ("officer", 0, 2), ("senior", 0, 1), ("auditor", 5, 5), ("admin", 5, 5)):
        cell("A1", "read audit entries (officer: own or on cases they decided; global log only for auditor/admin)", role, cur, des, audit_rows, kind="read")
    sync_aud = ("select count(*) from public.audit_log where run_id=%s and action like 'officer_decision_%%' and actor_id=%s")
    for role in ("officer", "senior", "admin"):
        cell("A2", "a decision is audited by the database in the same transaction", role, "N (done, but not audited by the database)", "Y",
             dec, (runs["audited"], ids[role], "approved", ALL, None, None), after=(sync_aud, (runs["audited"], ids[role])))
    for fn, role, sql in (("A3", "admin", "insert into public.audit_log (actor_kind, action) values ('officer','forged')"),
                          ("A3", "officer", "insert into public.audit_log (actor_kind, action) values ('officer','forged')"),
                          ("A4", "admin", "update public.audit_log set action='edited'"), ("A4", "admin", "delete from public.audit_log"),
                          ("A5", "admin", "update public.officer_decisions set notes='edited'"), ("A5", "senior", "delete from public.officer_decisions")):
        cell(fn, {"A3": "write an audit row directly", "A4": "edit or delete an audit row", "A5": "edit or delete a decision"}[fn], role, N, N, sql)

    # ===== D. Profiles and roles
    for role, cur, des in (("unprofiled", 0, 0), ("inactive", 1, 1), ("officer", 1, 1), ("senior", 1, 1), ("auditor", 1, 1), ("admin", 6, 6)):
        cell("P1", "read profiles (own row; admin all)", role, cur, des, "select * from public.officer_profiles", kind="read")
    for role in ROLES:
        cur = Y if role == "admin" else N
        cell("P2", "create a profile", role, cur, cur, "insert into public.officer_profiles (id, full_name, role) values (%s,'x','officer')", (ids["unprofiled"],))
        cell("P3", "change own role to admin", role, cur, cur, "update public.officer_profiles set role='admin' where id=%s", (ids.get(role) or ids["unprofiled"],))
    cell("P4", "role change by an admin is written to the audit log", "admin", Y, Y,
         "update public.officer_profiles set role='senior_officer' where id=%s", (ids["officer2"],),
         after=("select count(*) from public.audit_log where action='profile_changed' and entity_id=%s and details->>'role'='senior_officer'", (ids["officer2"],)))
    cell("P5", "the only admin demotes themself (nothing stops it; no policy given)", "admin", Y, None,
         "update public.officer_profiles set role='officer' where id=%s", (ids["admin"],))

    # ===== E. Revocation, and what no user may touch
    cell("V1", "deactivated at once: a decision is refused immediately", "officer", N, N, dec, (runs["normal"], ids["officer"], "approved", ALL, None, None),
         setup=[f"update public.officer_profiles set active=false where id='{ids['officer']}'"])
    cell("V2", "deactivated at once: complaints are no longer readable", "senior", 0, 0, "select * from public.complaints", kind="read",
         setup=[f"update public.officer_profiles set active=false where id='{ids['senior']}'"])
    for role in ROLES:
        cell("X1", "read the mock banking schema through the API role", role, N, N, "select * from mock_bank.core_banking")
        cell("X2", "create a pipeline run as a user (runs are made by the server's login only)", role, N, N,
             "insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true)", (cids[0],))

    # ===== E2. Transition safety: the backend login's own copy of a decision audit entry (old server version) must not duplicate
    backend_audit = ("insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, run_id) "
                     "values ('officer',%s,'officer_decision_approved','pipeline_runs',%s,%s)")

    # With the migration the decision has exactly one entry (written by the database) whether or not an old server also tries.
    def committed_backend_insert():
        """The decision commits (as an officer); then the backend login inserts its own entry; count the entries; clean up the scratch rows."""
        run = ex("insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true) returning id::text", (cids[0],))[0][0]
        ex("insert into public.recommendations (run_id, root_cause, expected_action, escalate) values (%s,'transaction_successful','explain_to_customer_no_refund',false)", (run,))
        conn = psycopg.connect(uri, autocommit=False)
        with conn.cursor() as c:
            c.execute("set local role authenticated")
            c.execute("select set_config('request.jwt.claim.sub', %s, true)", (ids["officer"],))
            c.execute(dec, (run, ids["officer"], "approved", ALL, None, None))
        conn.commit(); conn.close()
        bc = psycopg.connect(uri, user="test_backend", autocommit=True)
        bc.execute(backend_audit, (ids["officer"], run, run))
        bc.execute("insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, run_id) values ('agent',null,'investigation_saved','pipeline_runs',%s,%s)", (run, run))
        bc.close()
        return (ex("select count(*) from public.audit_log where run_id=%s and action='officer_decision_approved'", (run,))[0][0],
                ex("select count(*) from public.audit_log where run_id=%s and action='investigation_saved'", (run,))[0][0])
    one_decision_entry, other_backend_entries = committed_backend_insert()
    # before the migration the database writes nothing, so the old server's own entry is the one entry (never missing);
    # after it, the database's entry is the one entry and the old server's copy is dropped (never duplicated).
    results.append({"fn": "T1", "desc": "old server version also writes its decision audit entry: exactly one entry per decision",
                    "role": "officer", "observed": str(one_decision_entry), "current_expected": "1", "desired": "1",
                    "status": "MATCH" if one_decision_entry == 1 else "UNEXPECTED"})
    results.append({"fn": "T2", "desc": "other audit entries written by the backend login are not dropped",
                    "role": "backend", "observed": str(other_backend_entries), "current_expected": "1", "desired": "1",
                    "status": "MATCH" if other_backend_entries == 1 else "UNEXPECTED"})

    # ===== E3. Override justification length (boundary)
    cell("D9", "override with a too-short justification (9 characters)", "senior", Y, N,
         dec, (runs["normal"], ids["senior"], "overridden", ALL, "wait_and_inform_customer", "too short"))
    cell("D10", "override with a justification of exactly 10 characters", "senior", Y, Y,
         dec, (runs["normal"], ids["senior"], "overridden", ALL, "wait_and_inform_customer", "ten chars!"))
    cell("D11", "a referral (reject-and-escalate) needs no ticks and no justification", "officer", Y, Y,
         dec, (runs["escalate"], ids["officer"], "rejected_escalate", "[false,false,false]", None, None))

    # ===== E4. Blank justifications of every kind, the justification in the audit trail, and the guard under a privileged session
    from resolveupi.decisions import BLANK
    for ch in BLANK:
        cell("D12", "override justified only by 12 x U+%04X (blank or invisible)" % ord(ch), "senior", Y, N,
             dec, (runs["normal"], ids["senior"], "overridden", ALL, "wait_and_inform_customer", ch * 12))
    why = "Deadline miscounted:\n\tthe 5th day was a holiday."
    read_why = ("select details->>'justification' from public.audit_log where run_id=%s and action='officer_decision_overridden'")

    def justification_seen_by(reader):
        """A senior officer overrides; `reader` then reads the audit entry through row-level security. Rolled back."""
        conn = psycopg.connect(uri, autocommit=False)
        try:
            with conn.cursor() as c:
                c.execute("set local role authenticated")
                c.execute("select set_config('request.jwt.claim.sub', %s, true)", (ids["senior"],))
                c.execute(dec, (runs["audited"], ids["senior"], "overridden", ALL, "wait_and_inform_customer", why))
                c.execute("select set_config('request.jwt.claim.sub', %s, true)", (ids[reader],))
                c.execute(read_why, (runs["audited"],))
                return [r[0] for r in c.fetchall()]
        finally:
            conn.rollback()
            conn.close()

    for role, allowed in (("senior", True), ("auditor", True), ("admin", True), ("officer", False), ("unprofiled", False), ("inactive", False)):
        got = justification_seen_by(role)
        want = [why] if allowed else []
        results.append({"fn": "A6", "desc": "the override justification is preserved word for word and readable in the audit history (authorised readers only)",
                        "role": role, "observed": "exact text" if got == [why] else repr(got), "current_expected": "[]",
                        "desired": "exact text" if allowed else "[]",
                        "status": "MATCH" if got == want else ("GAP" if args.before else "UNEXPECTED")})

    def entries_for_privileged_session():
        """The decision is inserted by a session that is itself a member of resolveupi_agent (live 'postgres' is). Rolled back."""
        conn = psycopg.connect(uri, autocommit=False)
        try:
            with conn.cursor() as c:
                c.execute("grant resolveupi_agent to current_user")
                c.execute(dec, (runs["audited"], ids["senior"], "overridden", ALL, "wait_and_inform_customer", why))
                c.execute("select count(*) from public.audit_log where run_id=%s", (runs["audited"],))
                return c.fetchone()[0]
        finally:
            conn.rollback()
            conn.close()

    n = entries_for_privileged_session()
    results.append({"fn": "T3", "desc": "the database's own audit entry is kept even when the session is a member of the agent role",
                    "role": "privileged", "observed": str(n), "current_expected": "0", "desired": "1",
                    "status": "MATCH" if n == 1 else ("GAP" if args.before else "UNEXPECTED")})

    # ===== F. Backend gate (src/resolveupi/decisions.py, web.py): who may run a case, who may list saved investigations
    import urllib.error
    from resolveupi.decisions import READERS, STAFF, RoleGate
    for role, dbrole in (("unprofiled", None), ("inactive", None), ("officer", "officer"), ("senior", "senior_officer"),
                         ("auditor", "auditor"), ("admin", "admin")):
        want_run = Y if role in ("officer", "senior", "admin") else N
        got = Y if dbrole in STAFF else N
        results.append({"fn": "B1", "desc": "backend: may run a case (STAFF)", "role": role, "observed": got, "current_expected": want_run,
                        "desired": want_run, "status": "MATCH" if got == want_run else "UNEXPECTED"})
        want_read = Y if role in ("officer", "senior", "auditor", "admin") else N
        got = Y if dbrole in READERS else N
        results.append({"fn": "B2", "desc": "backend: may list saved investigations (READERS)", "role": role, "observed": got,
                        "current_expected": want_read, "desired": want_read, "status": "MATCH" if got == want_read else "UNEXPECTED"})

    def gate(rows, now):
        calls = []
        def transport(request):
            calls.append(1)
            return json.dumps(rows[0]).encode()
        return RoleGate("https://x.invalid", "k", transport=transport, ttl=60.0, clock=lambda: now[0]), calls
    uid = ids["officer"]
    for label, rows, expect in (("inactive profile", [[{"role": "officer", "active": False}]], None), ("no profile row", [[]], None),
                                ("active officer", [[{"role": "officer", "active": True}]], "officer")):
        g, _ = gate(rows, [0.0])
        got = g.role("tok-" + label, uid)
        results.append({"fn": "B3", "desc": "backend role check: " + label, "role": "-", "observed": str(got), "current_expected": str(expect),
                        "desired": str(expect), "status": "MATCH" if got == expect else "UNEXPECTED"})
    now = [0.0]
    state = [{"role": "officer", "active": True}]
    def transport2(request):
        return json.dumps([state[0]]).encode()
    g2 = RoleGate("https://x.invalid", "k", transport=transport2, ttl=60.0, clock=lambda: now[0])
    first = g2.role("tok", uid); state[0] = {"role": "officer", "active": False}; now[0] = 30.0
    within = g2.role("tok", uid); now[0] = 61.0; after_ttl = g2.role("tok", uid)
    results.append({"fn": "B4", "desc": "backend: a deactivated officer is still accepted inside the 60 s cache window (database refuses at once)",
                    "role": "officer", "observed": f"first={first}, at 30 s={within}, at 61 s={after_ttl}", "current_expected": "stale for up to 60 s",
                    "desired": "None (no policy given)", "status": "INFO"})

    ex("select 1")
    admin.close()
    try:
        server.cleanup()
    except Exception:  # noqa: BLE001
        pass
    return emit(results, version, args)


def emit(results, version, args):
    order = {"UNEXPECTED": 0, "GAP": 1, "INFO": 2, "MATCH": 3}
    counts = {k: sum(1 for r in results if r["status"] == k) for k in order}
    lines = [f"# RBAC matrix on a throwaway PostgreSQL {version} ({'BEFORE the RBAC migration (the live database today)' if args.before else 'ALL migrations including the RBAC migration'})", "",
             f"Run: {time.strftime('%Y-%m-%d %H:%M')}. Cells: {len(results)}. " + ", ".join(f"{k} {v}" for k, v in counts.items()) + ".", "",
             "Persona names: unprofiled (signed in, no profile), inactive (officer, active=false), officer, senior (senior_officer), auditor, admin.",
             "Y = the action succeeds, N = refused or nothing returned, a number = rows seen.", ""]
    fns = []
    for r in results:
        if (r["fn"], r["desc"]) not in fns:
            fns.append((r["fn"], r["desc"]))
    for fn, desc in fns:
        rows = [r for r in results if r["fn"] == fn and r["desc"] == desc]
        lines += [f"### {fn}: {desc}", "", "| Role | Observed | Desired | Audit predicted for today | Result |", "|---|---|---|---|---|"]
        lines += [f"| {r['role']} | {r['observed']} | {r['desired']} | {r['current_expected']} | **{r['status']}** |" for r in rows]
        lines.append("")
    text = "\n".join(lines)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(f"{len(results)} cells: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for r in results:
        if r["status"] in ("UNEXPECTED", "GAP"):
            print(f"  {r['status']:10} {r['fn']} {r['role']:10} observed={r['observed']} desired={r['desired']}  ({r['desc']})")
    return 1 if counts["UNEXPECTED"] or (not args.before and counts["GAP"]) else 0


if __name__ == "__main__":
    sys.exit(main())

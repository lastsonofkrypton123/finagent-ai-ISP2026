"""Validate the draft database migrations on a THROWAWAY PostgreSQL. Never touches Supabase.

    <venv>/python tools/validate_migrations.py --dir <empty temp folder outside the repo> [--report out.md]

Needs, in a throwaway virtual environment (not a project dependency, ADR 0010): pip install pgserver "psycopg[binary]"
It starts a private PostgreSQL in --dir, imitates the parts of Supabase the migrations use (test_support/supabase_shim.sql),
applies supabase/migrations/*.sql in order, then checks constraints, foreign keys, Row Level Security and
the permitted and prohibited operations of every role. The migrations are applied to this scratch server only.
Exit code 0 only if every check behaves as expected.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
DB = ROOT / "docs" / "design" / "database"

VERSION = []
RESULTS = []   # (group, check, expected, got, ok)


def record(group, check, expected, got):
    RESULTS.append((group, check, expected, got, expected == got))


class _Portable:
    """A private PostgreSQL started from a portable binaries folder, on a spare loopback port, in a temp folder.
    No service is installed; stop() shuts it down and the folder can then be deleted."""

    def __init__(self, data_dir, bin_dir, port=55437):
        import subprocess
        self.dir, self.bin, self.port = Path(data_dir), Path(bin_dir), port
        self.dir.mkdir(parents=True, exist_ok=True)
        run = lambda *a: subprocess.run([str(self.bin / a[0]), *a[1:]], check=True, capture_output=True, text=True)
        run("initdb.exe", "-D", str(self.dir / "data"), "-U", "postgres", "--auth=trust", "-E", "UTF8", "--locale=C")
        # The server inherits pg_ctl's output handles, so they must not be pipes or subprocess.run would wait for ever.
        subprocess.run([str(self.bin / "pg_ctl.exe"), "-D", str(self.dir / "data"), "-o", f"-p {port} -c listen_addresses=127.0.0.1",
                        "-l", str(self.dir / "log.txt"), "-w", "start"], check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._run = run

    def get_uri(self):
        return f"postgresql://postgres@127.0.0.1:{self.port}/postgres"

    def stop(self):
        self._run("pg_ctl.exe", "-D", str(self.dir / "data"), "-m", "fast", "-w", "stop")


def start_server(directory, pg_bin):
    if pg_bin:
        return _Portable(directory, pg_bin)
    import pgserver
    return pgserver.get_server(Path(directory), cleanup_mode="delete")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--pg-bin", default="", help="folder with initdb.exe and pg_ctl.exe (a portable PostgreSQL); default: pgserver's bundled 16")
    ap.add_argument("--schema", default="", help="write the resulting tables and columns as Markdown")
    args = ap.parse_args()
    import psycopg
    from psycopg import errors
    import load_dev_data

    server = start_server(args.dir, args.pg_bin)
    admin = psycopg.connect(server.get_uri(), autocommit=True)
    try:
        VERSION.append(admin.execute("show server_version").fetchone()[0])
    except Exception:  # noqa: BLE001
        VERSION.append("unknown")

    def ex(sql, params=None):
        with admin.cursor() as c:
            c.execute(sql, params)
            return c.fetchall() if c.description else None

    # ---- 1. migrations apply cleanly, in order
    ex((DB / "test_support" / "supabase_shim.sql").read_text(encoding="utf-8"))
    for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
        try:
            ex(f.read_text(encoding="utf-8"))
            record("migrations", f"{f.name} applies", "ok", "ok")
        except Exception as e:  # noqa: BLE001
            record("migrations", f"{f.name} applies", "ok", f"FAILED: {str(e).splitlines()[0]}")
            report(args.report)
            return 1

    # ---- structure
    tables = {r[0] for r in ex("select table_schema||'.'||table_name from information_schema.tables "
                               "where table_schema in ('public','mock_bank') and table_type='BASE TABLE'")}
    record("structure", "16 application tables exist", 16, len(tables))
    record("structure", "no eval_truth schema in the application database", 0,
           ex("select count(*) from information_schema.schemata where schema_name='eval_truth'")[0][0])
    no_rls = [t for (t,) in ex("select relname from pg_class c join pg_namespace n on n.oid=c.relnamespace "
                               "where n.nspname='public' and c.relkind='r' and relname not like 'ref_%' "
                               "and not (c.relrowsecurity and c.relforcerowsecurity)")]
    record("structure", "RLS enabled and forced on every non-reference public table", [], no_rls)
    record("structure", "foreign keys present (count)", True, ex("select count(*) from pg_constraint where contype='f'")[0][0] >= 14)
    record("structure", "root causes / actions seeded", (13, 10),
           (ex("select count(*) from public.ref_root_causes")[0][0], ex("select count(*) from public.ref_actions")[0][0]))
    from resolveupi.vocab import ACTIONS, ROOT_CAUSES  # the tables must equal vocab.py
    causes = {r[0] for r in ex("select code from public.ref_root_causes")}
    acts = {r[0] for r in ex("select code from public.ref_actions")}
    record("structure", "ref tables equal vocab.py", True, causes == set(ROOT_CAUSES) and acts == set(ACTIONS))
    for role in ("anon", "authenticated", "public"):
        n = ex("select count(*) from information_schema.table_privileges where table_schema='mock_bank' and grantee=%s", (role,))[0][0]
        record("structure", f"{role} has no privilege on mock_bank", 0, n)

    # ---- function hardening (the exposed API schema is public; helpers must not be callable from it)
    record("hardening", "no function lives in the exposed schema public", [],
           [r[0] for r in ex("select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public'")])
    loose = [r[0] for r in ex("select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace "
                              "where n.nspname='private' and p.prosecdef and not coalesce(p.proconfig @> array['search_path=\"\"'], false)")]
    record("hardening", "every security-definer function has an empty search_path", [], loose)
    for role in ("anon", "authenticated"):
        runnable = [r[0] for r in ex("select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace "
                                     "where n.nspname='private' and p.prorettype = 'trigger'::regtype and has_function_privilege(%s, p.oid, 'execute')", (role,))]
        record("hardening", f"{role} cannot execute any trigger function", [], runnable)
    record("hardening", "anon cannot execute the role helpers", False, ex("select has_function_privilege('anon', 'private.my_role()', 'execute')")[0][0])
    record("hardening", "anon has no usage on schema private", False, ex("select has_schema_privilege('anon', 'private', 'usage')")[0][0])
    record("hardening", "authenticated has no privilege on any sequence", 0,
           ex("select count(*) from information_schema.usage_privileges where object_schema='public' and object_type='SEQUENCE' and grantee in ('authenticated','anon')")[0][0])
    record("hardening", "no table in public or mock_bank is readable by anon", [],
           [r[0] for r in ex("select table_schema||'.'||table_name from information_schema.tables where table_schema in ('public','mock_bank') "
                             "and table_type='BASE TABLE' and has_table_privilege('anon', table_schema||'.'||table_name, 'select')")])

    # ---- the loader (dev data only), twice, then idempotence
    data = load_dev_data.read_dev_data()
    c1 = load_dev_data.load(psycopg.connect(server.get_uri()), data)
    c2 = load_dev_data.load(psycopg.connect(server.get_uri()), data)
    record("loader", "first load counts", {"complaints": 40, "core_banking": 38, "upi_switch": 38, "npci_status": 37}, c1)
    record("loader", "second load changes nothing (repeatable)", c1, c2)
    record("loader", "no held-out mock record in mock_bank", 0,
           sum(ex(f"select count(*) from mock_bank.{t} where txn_ref like '%EVL%'")[0][0] for t in ("core_banking", "upi_switch", "npci_status")))
    record("loader", "no held-out complaint in the database", 0, ex("select count(*) from public.complaints where complaint_ref like 'C-EVL%'")[0][0])
    record("loader", "held-out records skipped", {"core_banking": 19, "upi_switch": 19, "npci_status": 19}, data["skipped_heldout"])
    src = (ROOT / "tools" / "load_dev_data.py").read_text(encoding="utf-8")
    opened = [ln for ln in src.splitlines() if "complaints_eval" in ln and "open" in ln or "labels_" in ln and "open" in ln]
    record("loader", "loader code never opens held-out or label files", [], opened)

    # ---- people
    ids = {n: ex("insert into auth.users (email) values (%s) returning id::text", (n + "@test.invalid",))[0][0]
           for n in ("admin", "officer", "senior", "auditor", "inactive", "pending", "newuser")}
    for name, role, active in (("admin", "admin", True), ("officer", "officer", True), ("senior", "senior_officer", True),
                               ("auditor", "auditor", True), ("inactive", "officer", False)):
        ex("insert into public.officer_profiles (id, full_name, role, active) values (%s,%s,%s,%s)", (ids[name], name, role, active))
    cid = ex("select id::text from public.complaints where complaint_ref='C-DEV-001'")[0][0]
    run = ex("insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true) returning id::text", (cid,))[0][0]
    ex("insert into public.recommendations (run_id, root_cause, expected_action, escalate) values (%s,'transaction_successful','explain_to_customer_no_refund',false)", (run,))
    ex("insert into public.audit_log (actor_kind, action) values ('system','seed')")

    def attempt(role, uid, sql, params=None, kind="read"):
        """Run one statement as `role` with JWT subject `uid` in a transaction that is always rolled back."""
        conn = psycopg.connect(server.get_uri(), autocommit=False)
        try:
            with conn.cursor() as c:
                c.execute(f"set local role {role}")
                c.execute("select set_config('request.jwt.claim.sub', %s, true)", (uid or "",))
                try:
                    c.execute(sql, params)
                except errors.InsufficientPrivilege:
                    return "denied"
                except (errors.CheckViolation, errors.ForeignKeyViolation, errors.RaiseException, errors.UniqueViolation) as e:
                    return f"rejected:{type(e).__name__}:{e.diag.constraint_name or ''}"
                if kind == "read":
                    return f"rows={len(c.fetchall())}"
                return "ok" if c.rowcount != 0 else "blocked"
        finally:
            conn.rollback()
            conn.close()

    def check(group, who, what, expected, *a, **k):
        record(group, f"{who}: {what}", expected, attempt(*a, **k))

    dec = ("insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,%s,'[true,true,true]')")
    # ---- anon
    for t in ("complaints", "officer_profiles", "pipeline_runs", "recommendations", "audit_log", "officer_decisions"):
        check("anon", "anon", f"read {t}", "denied", "anon", None, f"select * from public.{t}")
    check("anon", "anon", "read mock_bank.core_banking", "denied", "anon", None, "select * from mock_bank.core_banking")
    # ---- signed in, no profile
    check("no profile", "pending", "sees no complaints", "rows=0", "authenticated", ids["pending"], "select * from public.complaints")
    check("no profile", "pending", "sees no officer profile", "rows=0", "authenticated", ids["pending"], "select * from public.officer_profiles")
    check("no profile", "pending", "cannot grant self admin", "denied", "authenticated", ids["pending"],
          "insert into public.officer_profiles (id, full_name, role) values (%s,'x','admin')", (ids["pending"],), "write")
    check("no profile", "pending", "cannot record a decision", "denied", "authenticated", ids["pending"], dec, (run, ids["pending"], "approved"), "write")
    # ---- deactivated officer
    check("inactive", "inactive officer", "sees no complaints", "rows=0", "authenticated", ids["inactive"], "select * from public.complaints")
    check("inactive", "inactive officer", "cannot record a decision", "denied", "authenticated", ids["inactive"], dec, (run, ids["inactive"], "approved"), "write")
    # ---- officer
    o = ids["officer"]
    check("officer", "officer", "reads the 40 dev complaints", "rows=40", "authenticated", o, "select * from public.complaints")
    check("officer", "officer", "reads agent outputs", "rows=1", "authenticated", o, "select * from public.recommendations")
    check("officer", "officer", "reads only own profile", "rows=1", "authenticated", o, "select * from public.officer_profiles")
    check("officer", "officer", "cannot read the audit log", "rows=0", "authenticated", o, "select * from public.audit_log")
    check("officer", "officer", "cannot read mock_bank", "denied", "authenticated", o, "select * from mock_bank.upi_switch")
    check("officer", "officer", "records own approval", "ok", "authenticated", o, dec, (run, o, "approved"), "write")
    check("officer", "officer", "cannot record a decision as someone else", "denied", "authenticated", o, dec, (run, ids["senior"], "approved"), "write")
    check("officer", "officer", "cannot override (senior only)", "denied", "authenticated", o,
          "insert into public.officer_decisions (run_id, officer_id, decision, checklist, override_action) values (%s,%s,'overridden','[true,true,true]','wait_and_inform_customer')",
          (run, o), "write")
    check("officer", "officer", "cannot make self admin", "blocked", "authenticated", o, "update public.officer_profiles set role='admin' where id=%s", (o,), "write")
    check("officer", "officer", "cannot add a profile", "denied", "authenticated", o,
          "insert into public.officer_profiles (id, full_name, role) values (%s,'x','officer')", (ids["newuser"],), "write")
    check("officer", "officer", "cannot create a complaint", "denied", "authenticated", o,
          "insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel) values ('C-X-1','web',now(),'t','typed')", None, "write")
    check("officer", "officer", "cannot create a run", "denied", "authenticated", o,
          "insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true)", (cid,), "write")
    check("officer", "officer", "cannot edit a recommendation", "denied", "authenticated", o, "update public.recommendations set escalate=true", None, "write")
    check("officer", "officer", "cannot write the audit log", "denied", "authenticated", o, "insert into public.audit_log (actor_kind, action) values ('officer','x')", None, "write")
    # ---- senior officer
    s = ids["senior"]
    check("senior", "senior officer", "can override with a written justification", "ok", "authenticated", s,
          "insert into public.officer_decisions (run_id, officer_id, decision, checklist, override_action, notes) values (%s,%s,'overridden','[true,true,true]','wait_and_inform_customer','Deadline was miscounted by the rule step.')",
          (run, s), "write")
    check("senior", "senior officer", "cannot override without a justification (migration 0007)", "rejected:CheckViolation:officer_decisions_override_needs_reason", "authenticated", s,
          "insert into public.officer_decisions (run_id, officer_id, decision, checklist, override_action) values (%s,%s,'overridden','[true,true,true]','wait_and_inform_customer')",
          (run, s), "write")
    # ---- auditor
    a = ids["auditor"]
    check("auditor", "auditor", "reads the audit log", "rows=6", "authenticated", a, "select * from public.audit_log")
    check("auditor", "auditor", "reads complaints", "rows=40", "authenticated", a, "select * from public.complaints")
    check("auditor", "auditor", "cannot record a decision", "denied", "authenticated", a, dec, (run, a, "approved"), "write")
    # ---- admin
    ad = ids["admin"]
    check("admin", "admin", "adds an officer profile", "ok", "authenticated", ad,
          "insert into public.officer_profiles (id, full_name, role) values (%s,'New','officer')", (ids["newuser"],), "write")
    check("admin", "admin", "reads all profiles", "rows=5", "authenticated", ad, "select * from public.officer_profiles")
    check("admin", "admin", "reads the audit log", "rows=6", "authenticated", ad, "select * from public.audit_log")
    check("admin", "admin", "cannot create agent outputs", "denied", "authenticated", ad,
          "insert into public.recommendations (run_id, root_cause, expected_action, escalate) values (%s,'transaction_successful','explain_to_customer_no_refund',false)", (run,), "write")
    # ---- agent role
    check("agent role", "agent", "reads mock_bank", "rows=38", "resolveupi_agent", None, "select * from mock_bank.core_banking")
    check("agent role", "agent", "cannot change mock_bank", "denied", "resolveupi_agent", None, "update mock_bank.core_banking set debit_amount=0", None, "write")
    check("agent role", "agent", "cannot delete from mock_bank", "denied", "resolveupi_agent", None, "delete from mock_bank.upi_switch", None, "write")
    check("agent role", "agent", "inserts a web complaint", "ok", "resolveupi_agent", None,
          "insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel) values ('C-WEB-1','web',now(),'t','typed')", None, "write")
    check("agent role", "agent", "inserts a run", "ok", "resolveupi_agent", None,
          "insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true)", (cid,), "write")
    check("agent role", "agent", "cannot edit a recommendation", "denied", "resolveupi_agent", None, "update public.recommendations set escalate=true", None, "write")
    check("agent role", "agent", "cannot delete a complaint", "denied", "resolveupi_agent", None, "delete from public.complaints", None, "write")
    check("agent role", "agent", "cannot read profiles", "denied", "resolveupi_agent", None, "select * from public.officer_profiles")
    check("agent role", "agent", "cannot read the audit log", "denied", "resolveupi_agent", None, "select * from public.audit_log")
    check("agent role", "agent", "appends to the audit log", "ok", "resolveupi_agent", None, "insert into public.audit_log (actor_kind, action) values ('agent','run_started')", None, "write")
    check("agent role", "agent", "cannot record an officer decision", "denied", "resolveupi_agent", None, dec, (run, ad, "approved"), "write")
    # ---- constraints (as the owner, so only the constraint can stop it)
    def owner(sql, params=None):
        return attempt("postgres", None, sql, params, "write")
    cons = [
        ("held-out complaint refused (dataset 'eval')", "insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel) values ('C-EVL-1','eval',now(),'t','typed')", None, "complaints_dataset_check"),
        ("non-synthetic complaint refused", "insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel, is_synthetic) values ('C-R-1','web',now(),'t','typed',false)", None, "complaints_is_synthetic_check"),
        ("complaint over 2000 characters refused", "insert into public.complaints (complaint_ref, dataset, received_at, text, source_channel) values ('C-L-1','web',now(),repeat('a',2001),'typed')", None, "complaints_text_check"),
        ("a reply marked sent is refused", "insert into public.reply_drafts (run_id, text, sent, is_mock) values (%s,'x',true,true)", (run,), "reply_drafts_sent_check"),
        ("compensation without a rule is refused", "update public.recommendations set compensation_inr=100, rule_id=null where run_id=%s", (run,), "recommendations_compensation_needs_rule"),
        ("unknown root cause refused (foreign key)", "update public.recommendations set root_cause='made_up' where run_id=%s", (run,), "recommendations_root_cause_fkey"),
        ("unknown action refused (foreign key)", "update public.recommendations set expected_action='made_up' where run_id=%s", (run,), "recommendations_expected_action_fkey"),
        ("run without a complaint refused (foreign key)", "insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (gen_random_uuid(),'multi_agent','recommendation',true)", None, "pipeline_runs_complaint_id_fkey"),
        ("override without an action refused", "insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,'overridden','[true, true, true]')", (run, ad), "officer_decisions_check"),
        ("badly formed mock reference refused", "insert into mock_bank.core_banking values ('TXN2026DEV00240','a','c',1,'INR',now(),'POSTED','NONE',null,'SRC-CBS','EV-X')", None, "core_banking_txn_ref_check"),
        ("duplicate evidence id refused", "insert into mock_bank.core_banking select 'TXN2026DEV9999',account_ref,customer_ref,debit_amount,currency,debit_timestamp,debit_status,reversal_status,reversal_timestamp,source_id,evidence_id from mock_bank.core_banking limit 1", None, "core_banking_evidence_id_key"),
        ("a second recommendation for one run refused", "insert into public.recommendations (run_id, root_cause, expected_action, escalate) values (%s,'transaction_successful','explain_to_customer_no_refund',false)", (run,), "recommendations_run_id_key"),
        ("a fourth lookup system refused", "insert into public.evidence_lookups (run_id, system, lookup_status, source_id, looked_up_at) values (%s,'bank_x','missing','S',now())", (run,), "evidence_lookups_system_check"),
    ]
    for label, sql, params, name in cons:
        got = owner(sql, params)
        record("constraints", f"{label} [{name}]", name, got.rsplit(":", 1)[-1] if got.startswith("rejected") else got)

    # ---- integrity: evidence of the same investigation, rule-backed compensation, review ticks, money type
    def mk_run(cid_):
        return ex("insert into public.pipeline_runs (complaint_id, architecture, status, is_mock) values (%s,'multi_agent','recommendation',true) returning id::text", (cid_,))[0][0]
    cid2 = ex("select id::text from public.complaints where complaint_ref='C-DEV-002'")[0][0]
    # `run` gets a bundle and a lookup; run_b (another investigation) gets its own
    ex("insert into public.evidence_bundles (run_id, txn_ref, agree, needs_human) values (%s,'TXN2026DEV0001',true,false)", (run,))
    ex("insert into public.evidence_lookups (run_id, system, lookup_status, txn_ref, source_id, evidence_id, record, looked_up_at) values "
       "(%s,'core_banking','success','TXN2026DEV0001','SRC-CBS','EV-CBS-DEV001','{\"txn_ref\":\"TXN2026DEV0001\",\"evidence_id\":\"EV-CBS-DEV001\"}',now())", (run,))
    run_b = mk_run(cid2)
    ex("insert into public.evidence_bundles (run_id, txn_ref, agree, needs_human) values (%s,'TXN2026DEV0002',true,false)", (run_b,))
    ex("insert into public.evidence_lookups (run_id, system, lookup_status, txn_ref, source_id, evidence_id, record, looked_up_at) values "
       "(%s,'core_banking','success','TXN2026DEV0002','SRC-CBS','EV-CBS-DEV002','{\"txn_ref\":\"TXN2026DEV0002\",\"evidence_id\":\"EV-CBS-DEV002\"}',now())", (run_b,))
    run3, run5 = mk_run(cid), mk_run(cid2)
    ex("insert into public.rule_results (run_id, rule_id, status, amount_inr, result) values (%s,'R1','calculated',150.00,'{}')", (run3,))
    ex("insert into public.rule_results (run_id, rule_id, status, result) values (%s,'R2','missing_input','{}')", (run3,))
    rec = ("insert into public.recommendations (run_id, root_cause, expected_action, escalate, rule_id, compensation_inr) "
           "values (%s,'failed_and_reversed_late','recommend_delay_compensation',false,%s,%s)")
    look = ("insert into public.evidence_lookups (run_id, system, lookup_status, txn_ref, source_id, evidence_id, record, looked_up_at) "
            "values (%s,'upi_switch',%s,%s,'SRC-SWITCH',%s,%s,now())")

    def both(label, expected, sql, params):
        got = owner(sql, params)
        record("integrity", label + (f" [{expected}]" if expected != "ok" else ""), expected,
               got.rsplit(":", 1)[-1] if got.startswith("rejected") else got)
    # compensation must match the run's calculated rule result
    both("compensation equal to the rule result is accepted", "ok", rec, (run3, "R1", 150.00))
    both("compensation different from the rule result is refused", "recommendations_compensation_matches_rule_fkey", rec, (run3, "R1", 99.00))
    both("compensation from a rule that was not calculated is refused", "recommendations_compensation_matches_rule_fkey", rec, (run3, "R2", 150.00))
    both("a rule that is not among the run's results is refused", "recommendations_rule_in_run_fkey", rec, (run3, "R9", None))
    both("another run's rule result cannot back the compensation", "recommendations_rule_in_run_fkey", rec, (run5, "R1", 150.00))
    both("compensation without a rule is refused", "recommendations_compensation_needs_rule", rec, (run3, None, 150.00))
    both("compensation 0 with no rule is accepted (as decision.py allows)", "ok", rec, (run3, None, 0))
    both("a rule result with an amount but not calculated is refused", "rule_results_amount_only_if_calculated",
         "insert into public.rule_results (run_id, rule_id, status, amount_inr, result) values (%s,'R3','missing_input',5,'{}')", (run3,))
    both("negative compensation refused", "recommendations_compensation_inr_check",
         "update public.recommendations set compensation_inr=-1, rule_id='X' where run_id=%s", (run,))
    # evidence must belong to the same investigation
    both("citing this run's own evidence is accepted", "ok", "update public.recommendations set evidence_ids=%s where run_id=%s", (["EV-CBS-DEV001"], run))
    both("citing another investigation's evidence is refused", "recommendations_evidence_same_run",
         "update public.recommendations set evidence_ids=%s where run_id=%s", (["EV-CBS-DEV002"], run))
    both("citing evidence that does not exist is refused", "recommendations_evidence_same_run",
         "update public.recommendations set evidence_ids=%s where run_id=%s", (["EV-NOPE"], run))
    both("a lookup for a different reference than the run's bundle is refused", "evidence_lookups_same_investigation_fkey",
         look, (run, "success", "TXN2026DEV0002", "EV-SW-DEV002", '{"txn_ref":"TXN2026DEV0002","evidence_id":"EV-SW-DEV002"}'))
    both("a lookup whose snapshot carries another evidence id is refused", "evidence_lookups_record_matches",
         look, (run, "success", "TXN2026DEV0001", "EV-SW-DEV001", '{"txn_ref":"TXN2026DEV0001","evidence_id":"EV-SW-OTHER"}'))
    both("a successful lookup without a snapshot is refused", "evidence_lookups_record_matches",
         look, (run, "success", "TXN2026DEV0001", "EV-SW-DEV001", None))
    both("a lookup without a bundle is refused (insert the bundle first)", "evidence_lookups_same_investigation_fkey",
         look, (run5, "success", "TXN2026DEV0009", "EV-SW-DEV009", '{"txn_ref":"TXN2026DEV0009","evidence_id":"EV-SW-DEV009"}'))
    both("the same evidence id twice in one run is refused", "evidence_lookups_run_evidence",
         look, (run, "success", "TXN2026DEV0001", "EV-CBS-DEV001", '{"txn_ref":"TXN2026DEV0001","evidence_id":"EV-CBS-DEV001"}'))
    # approval cannot skip the review checks (database level, so a direct API insert cannot bypass the page)
    d = "insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,%s,%s)"
    for label, ticks in (("one tick missing", "[true, true, false]"), ("no ticks", "[]"), ("only two ticks", "[true, true]"),
                         ("four ticks", "[true, true, true, true]"), ("ticks not an array", '{"a": true}'), ("ticks as text", '"yes"')):
        both(f"approval with {label} is refused", "officer_decisions_approval_needs_checks", d, (run, ad, "approved", ticks))
    both("an override with one tick missing is refused", "officer_decisions_approval_needs_checks",
         "insert into public.officer_decisions (run_id, officer_id, decision, checklist, override_action) values (%s,%s,'overridden','[true, false, true]','wait_and_inform_customer')", (run, ad))
    both("approval with all three ticks is accepted", "ok", d, (run, ad, "approved", "[true, true, true]"))
    both("a rejection (escalation) needs no ticks", "ok", d, (run, ad, "rejected_escalate", "[]"))
    run6 = mk_run(cid)   # a run with no recommendation (sent to a person)
    both("approving a run that has no recommendation is refused", "officer_decisions_needs_recommendation", d, (run6, ad, "approved", "[true, true, true]"))
    got = attempt("authenticated", o, d, (run, o, "approved", "[true, false, true]"), "write")
    record("integrity", "officer through the API path: approval with a missing tick is refused by the database [officer_decisions_approval_needs_checks]",
           "officer_decisions_approval_needs_checks", got.rsplit(":", 1)[-1] if got.startswith("rejected") else got)
    # money columns are NUMERIC(12,2); no floating-point or money type anywhere
    money = [("mock_bank", "core_banking", "debit_amount"), ("mock_bank", "upi_switch", "amount"),
             ("public", "intake_claims", "amount"), ("public", "rule_results", "amount_inr"), ("public", "recommendations", "compensation_inr")]
    for sch, tab, col in money:
        row = ex("select data_type, numeric_precision, numeric_scale from information_schema.columns where table_schema=%s and table_name=%s and column_name=%s", (sch, tab, col))
        record("money", f"{sch}.{tab}.{col} is numeric(12,2)", ("numeric", 12, 2), tuple(row[0]) if row else None)
    bad_types = ex("select table_schema||'.'||table_name||'.'||column_name from information_schema.columns where table_schema in ('public','mock_bank') "
                   "and data_type in ('real','double precision','money')")
    record("money", "no real, double precision or money column in the application schemas", [], [r[0] for r in bad_types])
    unlisted = ex("select table_schema||'.'||table_name||'.'||column_name from information_schema.columns where table_schema in ('public','mock_bank') "
                  "and column_name ~ '(amount|compensation|_inr$)' and column_name not in ('debit_amount','amount','amount_quote','amount_inr','compensation_inr')")
    record("money", "no other money-like column exists that this check does not cover", [], [r[0] for r in unlisted])
    # append-only, even for the owner
    ex("insert into public.officer_decisions (run_id, officer_id, decision, checklist) values (%s,%s,'approved','[true, true, true]')", (run, ad))
    record("append-only", "audit_log update refused (owner)", "rejected:RaiseException", attempt("postgres", None, "update public.audit_log set action='x'", None, "write").rsplit(":", 1)[0])
    record("append-only", "audit_log delete refused (owner)", "rejected:RaiseException", attempt("postgres", None, "delete from public.audit_log", None, "write").rsplit(":", 1)[0])
    record("append-only", "audit_log truncate refused (owner)", "rejected:RaiseException", attempt("postgres", None, "truncate public.audit_log", None, "write").rsplit(":", 1)[0])
    record("append-only", "officer_decisions update refused (owner)", "rejected:RaiseException", attempt("postgres", None, "update public.officer_decisions set notes='x'", None, "write").rsplit(":", 1)[0])
    record("append-only", "officer_decisions delete refused (owner)", "rejected:RaiseException", attempt("postgres", None, "delete from public.officer_decisions", None, "write").rsplit(":", 1)[0])
    record("audit", "a role change by an admin is logged", True,
           ex("select count(*) from public.audit_log where action='profile_changed'")[0][0] >= 5)
    if args.schema:
        rows = ex("""select c.table_schema, c.table_name, c.ordinal_position, c.column_name,
                          case when c.data_type = 'USER-DEFINED' then c.udt_name else c.data_type end,
                          c.is_nullable, coalesce(c.column_default, '')
                   from information_schema.columns c join information_schema.tables t using (table_schema, table_name)
                   where c.table_schema in ('public','mock_bank') and t.table_type = 'BASE TABLE'
                   order by 1, 2, 3""")
        pks = {(a, b): d for a, b, d in ex("""select tc.table_schema, tc.table_name, string_agg(k.column_name, ', ' order by k.ordinal_position)
                   from information_schema.table_constraints tc join information_schema.key_column_usage k using (constraint_name, table_schema, table_name)
                   where tc.constraint_type = 'PRIMARY KEY' group by 1, 2""")}
        fks = ex("""select n.nspname, cl.relname, pg_get_constraintdef(c.oid) from pg_constraint c
                   join pg_class cl on cl.oid = c.conrelid join pg_namespace n on n.oid = cl.relnamespace
                   where c.contype = 'f' and n.nspname in ('public','mock_bank') order by 1, 2, 3""")
        out, last = ["# Resulting schema (read back from the scratch database after all migrations)", ""], None
        for sch, tab, _, col, typ, nul, dflt in rows:
            if (sch, tab) != last:
                out += ["", f"## {sch}.{tab}", f"Primary key: {pks.get((sch, tab), '-')}", "", "| Column | Type | Null | Default |", "|---|---|---|---|"]
                last = (sch, tab)
            out.append(f"| {col} | {typ} | {'yes' if nul == 'YES' else 'no'} | {dflt.replace('|', '/')[:50]} |")
        out += ["", "## Foreign keys", ""] + [f"- `{a}.{b}`: {d}" for a, b, d in fks]
        Path(args.schema).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    admin.close()
    if hasattr(server, "stop"):
        server.stop()
    return report(args.report)


def report(path):
    bad = [r for r in RESULTS if not r[4]]
    lines = [f"# Migration validation report", "",
             f"Database: PostgreSQL {VERSION[0] if VERSION else '?'} (scratch server, Supabase lookalike shim; the real Supabase project was not touched).", "",
             f"Checks run: {len(RESULTS)}. Passed: {len(RESULTS) - len(bad)}. Failed: {len(bad)}.", "",
             "| Group | Check | Expected | Got | Result |", "|---|---|---|---|---|"]
    for g, c, e, got, ok in RESULTS:
        lines.append(f"| {g} | {c} | `{e}` | `{got}` | {'pass' if ok else '**FAIL**'} |")
    text = "\n".join(lines) + "\n"
    print(text if bad else f"All {len(RESULTS)} checks passed.")
    if path:
        Path(path).write_text(text, encoding="utf-8", newline="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

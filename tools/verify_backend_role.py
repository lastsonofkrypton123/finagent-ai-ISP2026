"""Check the restricted backend login against the REAL Supabase project, inside one transaction that is rolled back.

    python tools/verify_backend_role.py        # needs: pip install "psycopg[binary]" (ADR 0010) and RESOLVEUPI_BACKEND_DSN in .env

Creates a throwaway synthetic case (complaint, run, evidence, rule result, recommendation, reply draft, audit row) to prove what
the login may do, tries everything it must not do, then rolls back so nothing is stored. The DSN is read from .env and never printed.
Exit code 0 only if every check behaves as expected.
"""
import psycopg, re, json
from psycopg import errors
dsn=[l.split("=",1)[1].strip() for l in open(__import__("pathlib").Path(__file__).resolve().parents[1] / ".env", encoding="utf-8") if l.startswith("RESOLVEUPI_BACKEND_DSN=")][0]
conn=psycopg.connect(dsn, autocommit=False)
out=[]
def rec(name, got, want):
    out.append((name, got, want, got==want))
def run(name, sql, params=None, want="ok"):
    try:
        with conn.transaction():          # savepoint: a failure does not poison the rest
            cur=conn.execute(sql, params)
            n=cur.rowcount if cur.description is None else len(cur.fetchall())
            got="ok" if n!=0 or "select" not in sql.lower()[:7] else "ok"
            got=f"ok rows={n}" if want.startswith("ok rows") else "ok"
    except errors.InsufficientPrivilege: got="DENIED"
    except psycopg.errors.Error as e: got=f"ERROR {e.sqlstate} {e.diag.constraint_name or ''}".strip()
    rec(name, got, want)
cur=conn.execute("select current_user, (select rolsuper from pg_roles where rolname=current_user), (select rolbypassrls from pg_roles where rolname=current_user), (select rolcreaterole from pg_roles where rolname=current_user), (select rolcreatedb from pg_roles where rolname=current_user), true").fetchone()
rec("connects over TLS as the restricted login (not superuser/bypassrls/createrole/createdb)", (cur[0].startswith("resolveupi_backend"), cur[1], cur[2], cur[3], cur[4], cur[5]), (True, False, False, False, False, True) if conn.pgconn.ssl_in_use else "NO TLS")
rec("member of resolveupi_agent", conn.execute("select pg_has_role(current_user,'resolveupi_agent','member')").fetchone()[0], True)
# permitted
# Row counts are those of the synthetic dev dataset loaded on 20 Dec 2026.
for t,n in (("core_banking",38),("upi_switch",38),("npci_status",37)): run(f"read mock_bank.{t}", f"select * from mock_bank.{t}", want=f"ok rows={n}")
run("read ref_actions (no RLS policy for the agent: 0 rows by design, FK checks still work)", "select * from public.ref_actions", want="ok rows=0")
run("read ref_root_causes (same)", "select * from public.ref_root_causes", want="ok rows=0")
run("read officer_decisions", "select * from public.officer_decisions", want="ok rows=0")
# a whole synthetic case, inside one transaction that is rolled back at the end
cid=conn.execute("insert into public.complaints (complaint_ref,dataset,received_at,text,source_channel) values ('C-TEST-ROLLBACK','web',now(),'invented test complaint','typed') returning id").fetchone()[0]
rid=conn.execute("insert into public.pipeline_runs (complaint_id,architecture,status,is_mock) values (%s,'multi_agent','recommendation',true) returning id",(cid,)).fetchone()[0]
rec("insert complaint and run", True, True)
run("insert intake claim", "insert into public.intake_claims (run_id,status,claim) values (%s,'to_evidence','{}')", (rid,))
run("insert evidence bundle", "insert into public.evidence_bundles (run_id,txn_ref,agree,needs_human) values (%s,'TXN2026DEV0001',true,false)", (rid,))
run("insert evidence lookup", "insert into public.evidence_lookups (run_id,system,lookup_status,txn_ref,source_id,evidence_id,record,looked_up_at) values (%s,'core_banking','success','TXN2026DEV0001','SRC-CBS','EV-CBS-DEV001','{\"txn_ref\":\"TXN2026DEV0001\",\"evidence_id\":\"EV-CBS-DEV001\"}',now())", (rid,))
run("insert rule result", "insert into public.rule_results (run_id,rule_id,status,amount_inr,result) values (%s,'R1','calculated',100.00,'{}')", (rid,))
run("insert recommendation with matching compensation and own evidence", "insert into public.recommendations (run_id,root_cause,expected_action,escalate,rule_id,compensation_inr,evidence_ids) values (%s,'failed_and_reversed_late','recommend_delay_compensation',false,'R1',100.00,%s)", (rid,["EV-CBS-DEV001"]))
run("insert reply draft (not sent)", "insert into public.reply_drafts (run_id,language,text,is_mock) values (%s,'en','draft',true)", (rid,))
run("append an audit row", "insert into public.audit_log (actor_kind,action,run_id) values ('agent','test_rollback',%s)", (rid,))
run("read back its own run", "select * from public.pipeline_runs where id=%s", (rid,), want="ok rows=1")
# integrity through the real database
rid2=conn.execute("insert into public.pipeline_runs (complaint_id,architecture,status,is_mock) values (%s,'multi_agent','recommendation',true) returning id",(cid,)).fetchone()[0]
conn.execute("insert into public.rule_results (run_id,rule_id,status,amount_inr,result) values (%s,'R1','calculated',100.00,'{}')",(rid2,))
run("compensation that differs from the rule result is refused", "insert into public.recommendations (run_id,root_cause,expected_action,escalate,rule_id,compensation_inr) values (%s,'failed_and_reversed_late','recommend_delay_compensation',false,'R1',5.00)", (rid2,), want="ERROR 23503 recommendations_compensation_matches_rule_fkey")
run("recommendation citing evidence of another run is refused", "insert into public.recommendations (run_id,root_cause,expected_action,escalate,evidence_ids) values (%s,'failed_and_reversed_late','recommend_delay_compensation',false,%s)", (rid2,["EV-CBS-DEV001"]), want="ERROR 23514 recommendations_evidence_same_run")
run("reply marked sent is refused", "insert into public.reply_drafts (run_id,text,sent,is_mock) values (%s,'x',true,true)", (rid2,), want="ERROR 23514 reply_drafts_sent_check")
run("held-out complaint refused", "insert into public.complaints (complaint_ref,dataset,received_at,text,source_channel) values ('C-EVL-T','eval',now(),'t','typed')", want="ERROR 23514 complaints_dataset_check")
# prohibited
run("write to mock_bank", "insert into mock_bank.core_banking values ('TXN2026DEV9999','a','c',1,'INR',now(),'POSTED','NONE',null,'SRC-CBS','EV-X')", want="DENIED")
run("edit a recommendation", "update public.recommendations set escalate=true", want="DENIED")
run("edit a complaint", "update public.complaints set text='x'", want="DENIED")
run("delete a complaint", "delete from public.complaints", want="DENIED")
run("delete a run", "delete from public.pipeline_runs", want="DENIED")
run("read officer profiles", "select * from public.officer_profiles", want="DENIED")
run("write officer profiles", "insert into public.officer_profiles (id,full_name,role) values (gen_random_uuid(),'x','admin')", want="DENIED")
run("read the audit log", "select * from public.audit_log", want="DENIED")
run("edit the audit log", "update public.audit_log set action='x'", want="DENIED")
run("truncate the audit log", "truncate public.audit_log", want="DENIED")
run("record an officer decision", "insert into public.officer_decisions (run_id,officer_id,decision,checklist) values (%s,gen_random_uuid(),'rejected_escalate','[]')", (rid,), want="DENIED")
run("read auth.users", "select * from auth.users", want="DENIED")
run("call a private helper", "select private.my_role()", want="DENIED")
run("create a table in public", "create table public.hack (id int)", want="DENIED")
run("create a schema", "create schema hack", want="DENIED")
run("create a role", "create role hack nologin", want="DENIED")
run("drop a table", "drop table public.complaints", want="DENIED")
run("alter a table", "alter table public.complaints disable row level security", want="DENIED")
run("switch to postgres", "set role postgres", want="DENIED")
run("switch to authenticated (bypass RLS path)", "set role authenticated", want="DENIED")
run("read pg_authid", "select rolpassword from pg_authid", want="DENIED")
conn.rollback(); conn.close()
bad=[o for o in out if not o[3]]
for n,g,w,ok in out: print(("PASS " if ok else "FAIL ")+n+("" if ok else f"  got={g} want={w}"))
print(f"\n{len(out)-len(bad)}/{len(out)} as expected; transaction rolled back")
raise SystemExit(1 if bad else 0)

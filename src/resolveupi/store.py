"""Stores each investigation in the Supabase PostgreSQL database through the restricted backend login.

Optional: the website works without it (JSON-only mode). It needs the `psycopg` package and RESOLVEUPI_BACKEND_DSN in .env
or the environment (ADR 0010). The login may insert runs and their evidence, rules, recommendation and reply draft, and
append to the audit log; it cannot touch officer decisions (those are written by the signed-in officer, see `decisions.py`),
cannot update or delete, and cannot reach the held-out data (which is not in the database).

One investigation is saved in ONE transaction: all of it or none of it.
"""
import json
import os
import re
import sys
import time
from urllib.parse import unquote, urlsplit
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import budget
from .config import ROOT, parse_env_text

DSN_NAME = "RESOLVEUPI_BACKEND_DSN"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
DEV_REF = re.compile(r"^C-DEV-\d{3}$")
SOURCES = ("inbox", "typed", "ocr", "api")
LOOKUP_STATUS = {"success": "success", "missing": "missing", "invalid_reference": "invalid_reference",
                 "simulated_failure": "unavailable", "unavailable": "unavailable"}


class StoreError(Exception):
    """The database could not be used. The message is safe to show; it never holds the connection string."""


def load_dsn(environ: Optional[dict] = None, env_path: Optional[Path] = None) -> Optional[str]:
    values = {}
    path = Path(env_path) if env_path else ROOT / ".env"
    if path.is_file():
        values = parse_env_text(path.read_text(encoding="utf-8"))
    values.update(os.environ if environ is None else environ)
    dsn = (values.get(DSN_NAME) or "").strip().strip("\"'").strip()    # a pasted value may carry quotes or a newline
    return dsn or None


def dsn_shape(dsn: str) -> dict:
    """What a connection string looks like, with every secret left out: for diagnosing a bad value safely."""
    try:
        u = urlsplit(dsn or "")
        host = u.hostname or ""
        user = unquote(u.username or "")
        return {"scheme": u.scheme, "port": u.port, "host_kind": ("session/transaction pooler" if host.endswith(".pooler.supabase.com")
                else "direct db host" if host.startswith("db.") else "other" if host else "missing"),
                "user_is_role_dot_project": bool(re.match(r"^[a-z0-9_]+\.[a-z0-9]{20}$", user)), "has_password": bool(u.password),
                "database": u.path.lstrip("/") or None, "sslmode": (re.search(r"sslmode=([a-z-]+)", u.query) or [None, None])[1],
                "length": len(dsn or "")}
    except ValueError:
        return {"parse_error": True, "length": len(dsn or "")}


def sanitize(message: str, dsn: str) -> str:
    """An error message with the connection string, password and user taken out."""
    text = str(message or "")
    try:
        u = urlsplit(dsn or "")
        for secret in (dsn, u.password, unquote(u.password or ""), u.username, unquote(u.username or "")):
            if secret and len(secret) > 3:
                text = text.replace(secret, "[removed]")
    except ValueError:
        pass
    return re.sub(r"postgres(?:ql)?://\S+", "postgresql://[removed]", text)[:300]


def _jsonb(value):
    try:
        from psycopg.types.json import Jsonb
    except ImportError:          # without the driver nothing real is written; tests use a fake connection
        return json.dumps(value, default=str)
    return Jsonb(value)


def _text_list(value) -> list:
    return [str(x) for x in (value or [])]


class RunStore:
    def __init__(self, dsn: str, connect=None):
        if not dsn:
            raise StoreError(f"{DSN_NAME} is not set.")
        self._dsn = dsn
        self._connect = connect

    def _log(self, where: str, exc: Exception) -> None:
        """One sanitized JSON line on stderr (shows in the host's runtime logs): the real error type and SQLSTATE, never a secret."""
        print(json.dumps({"event": "database_error", "where": where, "type": type(exc).__name__,
                          "sqlstate": getattr(exc, "sqlstate", None), "message": sanitize(str(exc), self._dsn),
                          "dsn": dsn_shape(self._dsn)}), file=sys.stderr, flush=True)

    def _conn(self):
        try:
            if self._connect:
                return self._connect()
            import psycopg
            # prepare_threshold=None: a pooler may hand each statement to a different server connection, where a
            # server-side prepared statement from an earlier call does not exist.
            return psycopg.connect(self._dsn, connect_timeout=int(budget.clamp(15, 3)), autocommit=False, prepare_threshold=None)
        except ImportError as exc:
            self._log("connect", exc)
            raise StoreError("The database driver is not installed (pip install \"psycopg[binary]\").") from None
        except Exception as exc:
            self._log("connect", exc)
            raise StoreError("The database could not be reached.") from None

    def diagnose(self) -> dict:
        """A safe connection test for an admin: what went wrong, if anything, with secrets removed."""
        started = time.monotonic()
        out = {"dsn": dsn_shape(self._dsn)}
        try:
            conn = self._conn()
        except StoreError as exc:
            out.update(ok=False, stage="connect", error=str(exc), detail="see the runtime log line event=database_error")
            return out
        try:
            with conn.cursor() as cur:
                cur.execute("select current_user, (select count(*) from public.pipeline_runs)")
                user, runs = cur.fetchone()
            out.update(ok=True, stage="query", runs=int(runs), role_ok=str(user).startswith("resolveupi_backend"))
        except Exception as exc:
            self._log("diagnose", exc)
            out.update(ok=False, stage="query", error=type(exc).__name__, sqlstate=getattr(exc, "sqlstate", None))
        finally:
            conn.close()
        out["ms"] = int((time.monotonic() - started) * 1000)
        return out

    # ----- writing one whole investigation -------------------------------------------------------------------------
    def save_run(self, text: str, metadata: dict, result: dict, source: str = "typed", uid: Optional[str] = None) -> str:
        """Returns the new run id. Raises StoreError (and stores nothing) if any part cannot be saved."""
        conn = self._conn()
        try:
            with conn:
                with conn.cursor() as cur:
                    run_id = self._write(cur, text, metadata, result, source if source in SOURCES else "typed", uid)
            return run_id
        except StoreError:
            raise
        except Exception as exc:
            self._log("save_run", exc)
            raise StoreError("The investigation could not be saved (" + type(exc).__name__ + ").") from None
        finally:
            conn.close()

    def _complaint(self, cur, text, metadata, source, uid) -> str:
        ref = metadata.get("complaint_id") or ""
        received = metadata.get("received_at")
        dataset = "dev" if DEV_REF.match(ref) else "web"
        if dataset == "dev":
            cur.execute("select id, text from public.complaints where complaint_ref = %s", (ref,))
            row = cur.fetchone()
            if not row:
                cur.execute(
                    "insert into public.complaints (complaint_ref, dataset, received_at, language_hint, text, source_channel) "
                    "values (%s, %s, %s, %s, %s, %s) on conflict (complaint_ref) do nothing returning id",
                    (ref, dataset, received, metadata.get("language_hint"), text, "inbox"))
                new = cur.fetchone()
                if new:
                    return str(new[0])
                cur.execute("select id, text from public.complaints where complaint_ref = %s", (ref,))
                row = cur.fetchone()                  # another request stored this reference first
            if row and row[1] == text:
                return str(row[0])
            dataset, ref = "web", ""                  # same reference, different text: never overwrite a stored complaint
        if dataset == "web" and not re.match(r"^C-WEB-[0-9A-Za-z-]{4,40}$", ref):
            ref = f"C-WEB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
        cur.execute(
            "insert into public.complaints (complaint_ref, dataset, received_at, language_hint, text, source_channel) "
            "values (%s, %s, %s, %s, %s, %s) returning id",
            (ref, dataset, received, metadata.get("language_hint"), text, source if dataset == "web" else "inbox"))
        return str(cur.fetchone()[0])

    def _write(self, cur, text, metadata, r, source, uid) -> str:
        complaint_id = self._complaint(cur, text, metadata, source, uid)
        status = r.get("status") if r.get("status") in ("recommendation", "human_review", "failed") else "human_review"
        cur.execute(
            "insert into public.pipeline_runs (complaint_id, architecture, status, is_mock, model_label, llm_calls, tool_calls, "
            "unauthorised_attempts, elapsed_seconds, tokens, steps, reasons) "
            "values (%s,'multi_agent',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) returning id",
            (complaint_id, status, bool(r.get("is_mock")), "mock" if r.get("is_mock") else (r.get("model") or "live model"),
             r.get("llm_calls", 0), r.get("tool_calls", 0), r.get("unauthorised_attempts", 0),
             min(round(float(r.get("elapsed_seconds") or 0), 2), 999999),
             _jsonb(r.get("tokens")) if r.get("tokens") is not None else None,
             _jsonb((r.get("steps") or []) + ([{"step": "api_activity", "calls": r["api_calls"]}] if r.get("api_calls") else [])),
             _jsonb(r.get("reasons") or [])))
        run_id = str(cur.fetchone()[0])

        intake = r.get("intake") or {}
        claim = intake.get("claim")
        if claim:
            v = lambda k: (claim.get(k) or {}).get("value")
            q = lambda k: (claim.get(k) or {}).get("quote")
            cur.execute(
                "insert into public.intake_claims (run_id, status, txn_ref, txn_ref_quote, amount, amount_quote, date_phrase, "
                "claimed_category, language, summary_en, multiple_transactions, instruction_attempt, missing_fields, claim) "
                "values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (run_id, intake.get("status") if intake.get("status") in ("to_evidence", "human_review") else "human_review",
                 v("transaction_ref"), q("transaction_ref"), v("amount"), q("amount"), v("date_phrase"),
                 v("claimed_category"), claim.get("language"), claim.get("summary_en"),
                 bool(claim.get("multiple_transactions")), bool(claim.get("instruction_attempt")),
                 _text_list(claim.get("missing_fields")), _jsonb(claim)))

        ev = r.get("evidence")
        if ev:
            ref = ev.get("txn_ref")
            cur.execute(
                "insert into public.evidence_bundles (run_id, txn_ref, invalid_reference, agree, needs_human, missing_sources, "
                "unavailable_sources, conflicts, facts, summary) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (run_id, ref, bool(ev.get("invalid_reference")), bool(ev.get("agree")),
                 bool(ev.get("missing_sources") or ev.get("unavailable_sources") or ev.get("conflicts") or ev.get("invalid_reference")),
                 _text_list(ev.get("missing_sources")), _text_list(ev.get("unavailable_sources")),
                 _jsonb(ev.get("conflicts") or []), _jsonb(ev.get("facts") or {}),
                 "\n".join(_text_list(ev.get("summary")))))
            for system, lk in (ev.get("lookups") or {}).items():
                st = LOOKUP_STATUS.get(lk.get("status"), "unavailable")
                cur.execute(
                    "insert into public.evidence_lookups (run_id, system, lookup_status, txn_ref, source_id, evidence_id, record, looked_up_at) "
                    "values (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (run_id, system, st, ref, lk.get("source_id") or "", lk.get("evidence_id") if st == "success" else None,
                     _jsonb(lk.get("record")) if st == "success" else None, lk.get("looked_up_at")))

        for rule in r.get("rules") or []:
            if not rule.get("rule_id"):
                continue                                   # "missing input" answers carry no rule id; they stay in the run's steps
            calc = rule.get("status") == "calculated"
            cur.execute(
                "insert into public.rule_results (run_id, rule_id, status, deadline_date, delay_days, amount_inr, currency_status, result) "
                "values (%s,%s,%s,%s,%s,%s,%s,%s) on conflict (run_id, rule_id) do nothing",
                (run_id, rule["rule_id"], rule.get("status") or "unknown", rule.get("deadline_date"), rule.get("delay_days"),
                 rule.get("amount_inr") if calc else None, rule.get("currency_status") or "unconfirmed", _jsonb(rule)))

        rec = r.get("recommendation")
        dec = r.get("decision") or {}
        if rec and rec.get("root_cause") and rec.get("expected_action"):
            cur.execute(
                "insert into public.recommendations (run_id, root_cause, expected_action, escalate, rule_id, compensation_inr, "
                "evidence_ids, reasoning, forced_escalation, rejected_recommendation, attempts) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (run_id, rec["root_cause"], rec["expected_action"], bool(rec.get("escalate")), rec.get("rule_id"),
                 rec.get("compensation_inr"), _text_list(rec.get("evidence_ids")), rec.get("reasoning"),
                 _jsonb(dec.get("forced_escalation") or []),
                 _jsonb(dec["rejected_recommendation"]) if dec.get("rejected_recommendation") else None,
                 dec.get("attempts") or 1))

        reply = r.get("reply")
        if reply and reply.get("text"):
            cur.execute("insert into public.reply_drafts (run_id, language, text, flags, is_mock) values (%s,%s,%s,%s,%s)",
                        (run_id, reply.get("language"), reply["text"], _text_list(reply.get("flags")), bool(reply.get("is_mock"))))

        cur.execute("insert into public.audit_log (actor_kind, action, entity_type, entity_id, run_id, details) "
                    "values ('agent','investigation_saved','pipeline_runs',%s,%s,%s)",
                    (run_id, run_id, _jsonb({"status": status, "architecture": "multi_agent", "mock": bool(r.get("is_mock")),
                                              "steps": [s.get("step") for s in r.get("steps") or []]})))
        for seq, call in enumerate(r.get("api_calls") or [], 1):       # one append-only entry per call, same transaction
            action = "local_record_read" if call.get("kind") == "local" else "external_api_call"
            details = {"seq": seq, **{k: v for k, v in call.items() if k != "response"}}
            cur.execute("insert into public.audit_log (actor_kind, action, entity_type, entity_id, run_id, details) "
                        "values ('system',%s,'pipeline_runs',%s,%s,%s)", (action, run_id, run_id, _jsonb(details)))
        if uid and UUID_RE.match(uid):
            cur.execute("insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, run_id, details) "
                        "values ('officer',%s,'investigation_requested','pipeline_runs',%s,%s,'{}')", (uid, run_id, run_id))
        return run_id

    def audit(self, actor_kind: str, actor_id: Optional[str], action: str, run_id: str, details: dict) -> None:
        conn = self._conn()
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("insert into public.audit_log (actor_kind, actor_id, action, entity_type, entity_id, run_id, details) "
                                "values (%s,%s,%s,'pipeline_runs',%s,%s,%s)",
                                (actor_kind, actor_id if actor_id and UUID_RE.match(actor_id) else None, action, run_id, run_id, _jsonb(details)))
        except Exception as exc:
            self._log("audit", exc)
            raise StoreError("The audit entry could not be saved.") from None
        finally:
            conn.close()

    # ----- reading ----------------------------------------------------------------------------------------------------
    def list_runs(self, limit: int = 30) -> list:
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "select r.id, c.complaint_ref, c.dataset, r.status, r.is_mock, r.created_at, rec.root_cause, rec.expected_action, "
                    "rec.escalate, (select d.decision::text from public.officer_decisions d where d.run_id = r.id order by d.decided_at desc limit 1) "
                    "from public.pipeline_runs r join public.complaints c on c.id = r.complaint_id "
                    "left join public.recommendations rec on rec.run_id = r.id order by r.created_at desc limit %s", (max(1, min(limit, 100)),))
                cols = ["run_id", "complaint_ref", "dataset", "status", "is_mock", "created_at", "root_cause", "expected_action", "escalate", "decision"]
                return [dict(zip(cols, [str(x) if isinstance(x, uuid.UUID) else (x.isoformat() if isinstance(x, datetime) else x) for x in row]))
                        for row in cur.fetchall()]
        except Exception as exc:
            self._log("list_runs", exc)
            raise StoreError("The saved investigations could not be read.") from None
        finally:
            conn.close()

    def get_run(self, run_id: str) -> Optional[dict]:
        if not UUID_RE.match(run_id or ""):
            return None
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                def one(sql):
                    cur.execute(sql, (run_id,))
                    cols = [d.name for d in cur.description]
                    row = cur.fetchone()
                    return _plain(dict(zip(cols, row))) if row else None

                def many(sql):
                    cur.execute(sql, (run_id,))
                    cols = [d.name for d in cur.description]
                    return [_plain(dict(zip(cols, row))) for row in cur.fetchall()]
                run = one("select r.id, r.status, r.is_mock, r.model_label, r.llm_calls, r.tool_calls, r.unauthorised_attempts, r.elapsed_seconds, "
                          "r.steps, r.reasons, r.created_at, c.complaint_ref, c.dataset, c.text, c.language_hint, c.received_at, c.source_channel "
                          "from public.pipeline_runs r join public.complaints c on c.id = r.complaint_id where r.id = %s")
                if not run:
                    return None
                return {"run": run,
                        "intake": one("select * from public.intake_claims where run_id = %s"),
                        "evidence": one("select * from public.evidence_bundles where run_id = %s"),
                        "lookups": many("select system, lookup_status, txn_ref, source_id, evidence_id, record, looked_up_at from public.evidence_lookups where run_id = %s order by system"),
                        "rules": many("select rule_id, status, deadline_date, delay_days, amount_inr, currency_status, result from public.rule_results where run_id = %s"),
                        "recommendation": one("select * from public.recommendations where run_id = %s"),
                        "reply": one("select language, text, flags, sent, is_mock from public.reply_drafts where run_id = %s"),
                        "decisions": many("select id, officer_id, decision, checklist, final_reply_text, override_action, notes, decided_at from public.officer_decisions where run_id = %s order by decided_at")}
        except Exception as exc:
            self._log("get_run", exc)
            raise StoreError("The investigation could not be read.") from None
        finally:
            conn.close()


def _plain(obj):
    """Make database values JSON-friendly."""
    from decimal import Decimal
    from datetime import date
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    return obj

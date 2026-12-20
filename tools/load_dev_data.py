"""Load the DEVELOPMENT complaints and the matching mock banking records into PostgreSQL. Repeatable (upserts).

    set RESOLVEUPI_LOADER_DSN=postgresql://user:password@host:5432/dbname      (never commit it)
    python tools/load_dev_data.py --dry-run     # counts only, no database needed
    python tools/load_dev_data.py               # needs: pip install "psycopg[binary]"  (see ADR 0010)

Safety rules, enforced in code and tested:
- It reads only data/cases/complaints_dev.json and the DEV records of data/mock/*.json. It never opens
  data/cases/complaints_eval.json or anything in eval_truth/, and it skips every mock record that belongs to the
  held-out cases (reference containing EVL). The held-out set must stay outside the application database.
- It never writes to any JSON file.
- It needs a role that may INSERT into mock_bank.* (the migration owner or service role), not the least-privilege
  resolveupi_agent role, which can only read mock_bank.
Synthetic data only.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV_REF = re.compile(r"^TXN\d{4}DEV\d{4}$")
COMPLAINTS = ROOT / "data" / "cases" / "complaints_dev.json"
MOCK = {"core_banking": ROOT / "data" / "mock" / "core_banking.json",
        "upi_switch": ROOT / "data" / "mock" / "upi_switch.json",
        "npci_status": ROOT / "data" / "mock" / "npci_status.json"}
COLUMNS = {
    "core_banking": ["txn_ref", "account_ref", "customer_ref", "debit_amount", "currency", "debit_timestamp",
                     "debit_status", "reversal_status", "reversal_timestamp", "source_id", "evidence_id"],
    "upi_switch": ["txn_ref", "rrn", "amount", "currency", "initiated_at", "payer_vpa", "payee_vpa", "status",
                   "response_code", "source_id", "evidence_id"],
    "npci_status": ["txn_ref", "rrn", "npci_status", "settlement_status", "settlement_date", "last_updated",
                    "source_id", "evidence_id"],
}


def read_dev_data(root: Path = ROOT) -> dict:
    """The rows to load, from the JSON files, with the held-out records left out. Pure: no database."""
    complaints = json.loads((root / "data" / "cases" / "complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
    if any("EVL" in c["complaint_id"] for c in complaints):
        raise SystemExit("complaints_dev.json holds a held-out complaint: refusing to load.")
    out = {"complaints": complaints, "skipped_heldout": {}}
    for name in COLUMNS:
        records = json.loads((root / "data" / "mock" / f"{name}.json").read_text(encoding="utf-8"))["records"]
        out[name] = [r for r in records if DEV_REF.match(r["txn_ref"])]
        out["skipped_heldout"][name] = len(records) - len(out[name])
    return out


def load(conn, data: dict) -> dict:
    """Upsert everything in one transaction. `conn` is an open psycopg connection. Returns the table counts."""
    with conn.transaction():
        with conn.cursor() as cur:
            for c in data["complaints"]:
                cur.execute(
                    """insert into public.complaints (complaint_ref, dataset, received_at, language_hint, text, source_channel)
                       values (%s, 'dev', %s, %s, %s, 'inbox')
                       on conflict (complaint_ref) do update set received_at = excluded.received_at,
                         language_hint = excluded.language_hint, text = excluded.text""",
                    (c["complaint_id"], c["received_at"], c.get("language_hint"), c["text"]))
            for name, cols in COLUMNS.items():
                marks = ", ".join(["%s"] * len(cols))
                update = ", ".join(f"{c} = excluded.{c}" for c in cols if c != "txn_ref")
                sql = (f"insert into mock_bank.{name} ({', '.join(cols)}) values ({marks}) "
                       f"on conflict (txn_ref) do update set {update}")
                for r in data[name]:
                    cur.execute(sql, [r.get(c) for c in cols])
        counts = {}
        with conn.cursor() as cur:
            cur.execute("select count(*) from public.complaints where dataset = 'dev'")
            counts["complaints"] = cur.fetchone()[0]
            for name in COLUMNS:
                cur.execute(f"select count(*) from mock_bank.{name}")
                counts[name] = cur.fetchone()[0]
    expected = {"complaints": len(data["complaints"]), **{n: len(data[n]) for n in COLUMNS}}
    if counts != expected:
        raise SystemExit(f"Row counts after loading {counts} differ from the JSON {expected}.")
    return counts


def _lit(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def to_sql(data: dict) -> str:
    """The same upserts as load(), as one reviewable SQL script in a single transaction (for the Supabase SQL Editor
    or the management API, so no owner-level password has to be stored). Contains only the dev rows."""
    out = ["begin;"]
    for c in data["complaints"]:
        out.append("insert into public.complaints (complaint_ref, dataset, received_at, language_hint, text, source_channel) values (%s, 'dev', %s, %s, %s, 'inbox') "
                   "on conflict (complaint_ref) do update set received_at = excluded.received_at, language_hint = excluded.language_hint, text = excluded.text;"
                   % (_lit(c["complaint_id"]), _lit(c["received_at"]), _lit(c.get("language_hint")), _lit(c["text"])))
    for name, cols in COLUMNS.items():
        update = ", ".join(f"{c} = excluded.{c}" for c in cols if c != "txn_ref")
        for r in data[name]:
            out.append(f"insert into mock_bank.{name} ({', '.join(cols)}) values ({', '.join(_lit(r.get(c)) for c in cols)}) "
                       f"on conflict (txn_ref) do update set {update};")
    out.append("commit;")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="read the JSON and print counts; touch no database")
    ap.add_argument("--emit-sql", metavar="FILE", help="write the dev rows as a reviewable SQL script and exit; touch no database")
    args = ap.parse_args(argv)
    data = read_dev_data()
    summary = {"complaints": len(data["complaints"]), **{n: len(data[n]) for n in COLUMNS}}
    print("to load:", summary, "| held-out mock records skipped:", data["skipped_heldout"])
    if args.emit_sql:
        Path(args.emit_sql).write_text(to_sql(data), encoding="utf-8")
        print("wrote", args.emit_sql)
        return 0
    if args.dry_run:
        return 0
    dsn = os.environ.get("RESOLVEUPI_LOADER_DSN")
    if not dsn:
        print("Set RESOLVEUPI_LOADER_DSN (a loader-role connection string kept outside the repo).", file=sys.stderr)
        return 2
    try:
        import psycopg
    except ImportError:
        print('psycopg is not installed: pip install "psycopg[binary]" (see ADR 0010).', file=sys.stderr)
        return 2
    with psycopg.connect(dsn) as conn:
        print("loaded:", load(conn, data))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Read-only lookups into the three mock banking systems (ADR 0007).

Each lookup returns one of four statuses and never changes anything. Records are returned
exactly as stored; conflicts and gaps are reported by the caller, never resolved here.
All data is synthetic.
"""
import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "mock"
SYSTEMS = ("core_banking", "upi_switch", "npci_status")

SUCCESS, MISSING, INVALID, SIM_FAIL = "success", "missing", "invalid_reference", "simulated_failure"

# Valid shape: TXN + year + 3-4 letters + 4 digits, e.g. TXN2026DEV0001. Strict on purpose:
# the reference comes from an LLM or a user, so it is untrusted input.
_REF = re.compile(r"TXN[0-9]{4}[A-Z]{3,4}[0-9]{4}")  # [0-9], not \d: \d also matches non-ASCII digits
# Test hook for the "simulated failure" status: these references make one system time out.
SIMULATED_FAILURES = {"TXN2026FAIL0001": {"upi_switch"}, "TXN2026FAIL0002": set(SYSTEMS)}


def is_valid_ref(txn_ref):
    return isinstance(txn_ref, str) and len(txn_ref) <= 24 and _REF.fullmatch(txn_ref) is not None


def _result(status, system, txn_ref, record=None, message=""):
    return {"status": status, "system": system, "txn_ref": txn_ref if status != INVALID else None,
            "record": record, "message": message}


def _lookup(system, txn_ref, data_dir=None):
    if not is_valid_ref(txn_ref):
        return _result(INVALID, system, None, message="Reference is not a valid transaction reference.")
    if system in SIMULATED_FAILURES.get(txn_ref, ()):
        return _result(SIM_FAIL, system, txn_ref, message=f"{system} did not respond (simulated).")
    try:
        path = Path(data_dir or DATA_DIR) / f"{system}.json"
        records = json.loads(path.read_text(encoding="utf-8"))["records"]
        hits = [r for r in records if r.get("txn_ref") == txn_ref]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _result(SIM_FAIL, system, txn_ref, message=f"{system} unreadable ({type(exc).__name__}).")
    if not hits:
        return _result(MISSING, system, txn_ref, message=f"No record in {system}.")
    if len(hits) > 1:  # should not happen; never pick one silently
        return _result(SIM_FAIL, system, txn_ref, message=f"{system} returned duplicate records.")
    return _result(SUCCESS, system, txn_ref, record=dict(hits[0]))


def lookup_core_banking(txn_ref, data_dir=None):
    return _lookup("core_banking", txn_ref, data_dir)


def lookup_upi_switch(txn_ref, data_dir=None):
    return _lookup("upi_switch", txn_ref, data_dir)


def lookup_npci_status(txn_ref, data_dir=None):
    return _lookup("npci_status", txn_ref, data_dir)


def lookup_all(txn_ref, data_dir=None):
    """{system: lookup result} for all three systems."""
    return {s: _lookup(s, txn_ref, data_dir) for s in SYSTEMS}

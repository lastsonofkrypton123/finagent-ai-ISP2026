"""Read-only lookups into the three mock banking systems (ADR 0007).

Every lookup returns a LookupResult with one of four explicit statuses. Records are
returned exactly as stored: delayed, missing or conflicting data is never resolved or
filled in here. Nothing in this module can change a record or move money, and it never
reads ground-truth labels.
"""
import copy
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Optional

SUCCESS = "success"
MISSING = "missing"
INVALID_REFERENCE = "invalid_reference"
SIMULATED_FAILURE = "simulated_failure"
UNAVAILABLE = "unavailable"          # a remote source that gave no usable answer (bank_client.py)
STATUSES = (SUCCESS, MISSING, INVALID_REFERENCE, SIMULATED_FAILURE, UNAVAILABLE)

SYSTEMS = ("core_banking", "upi_switch", "npci_status")
SOURCE_IDS = {"core_banking": "SRC-CBS", "upi_switch": "SRC-SWITCH", "npci_status": "SRC-NPCI"}
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "mock"
REF_PATTERN = re.compile(r"^TXN\d{4}[A-Z]{3}\d{4}$")


@dataclass(frozen=True)
class LookupResult:
    system: str
    txn_ref: str
    status: str
    looked_up_at: str
    source_id: str
    record: Optional[dict] = None
    evidence_id: Optional[str] = None  # only a found record has one
    message: str = ""
    call: Optional[dict] = None        # how a remote source was called; not part of the evidence


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class MockBanking:
    """The three mock systems, read only. `simulated_failures` holds (system, txn_ref) pairs
    whose lookup should behave as if the system were down."""

    def __init__(self, data_dir: Path = DATA_DIR, simulated_failures: Iterable = (),
                 clock: Callable[[], str] = _now):
        self._records = {}
        for system in SYSTEMS:
            payload = json.loads((Path(data_dir) / f"{system}.json").read_text(encoding="utf-8"))
            self._records[system] = {r["txn_ref"]: r for r in payload["records"]}
        self._failures = set(simulated_failures)
        self._clock = clock

    def lookup(self, system: str, txn_ref: str) -> LookupResult:
        if system not in SYSTEMS:
            raise ValueError(f"unknown system {system!r}")
        source, when = SOURCE_IDS[system], self._clock()

        def result(status, record=None, message=""):
            evidence = record.get("evidence_id") if record else None
            return LookupResult(system, str(txn_ref), status, when, source, record, evidence, message)

        if not isinstance(txn_ref, str) or not REF_PATTERN.match(txn_ref):
            return result(INVALID_REFERENCE, message="reference is not in the expected format")
        if (system, txn_ref) in self._failures:
            return result(SIMULATED_FAILURE, message=f"{system} did not respond (simulated)")
        found = self._records[system].get(txn_ref)
        if found is None:
            return result(MISSING, message=f"no record for this reference in {system}")
        return result(SUCCESS, copy.deepcopy(found))  # a copy, so callers cannot alter the store

    def core_banking(self, txn_ref: str) -> LookupResult:
        return self.lookup("core_banking", txn_ref)

    def upi_switch(self, txn_ref: str) -> LookupResult:
        return self.lookup("upi_switch", txn_ref)

    def npci_status(self, txn_ref: str) -> LookupResult:
        return self.lookup("npci_status", txn_ref)

    def all_systems(self, txn_ref: str) -> dict:
        """All three lookups for one reference, side by side, unreconciled."""
        return {system: self.lookup(system, txn_ref) for system in SYSTEMS}

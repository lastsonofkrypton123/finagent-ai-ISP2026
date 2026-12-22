"""Evidence gathering: a deterministic code module, not an AI agent (ADR 0009).

For a transaction reference it always runs the same three read-only lookups (core banking, UPI switch,
NPCI status) and returns what they said, side by side. Code computes three kinds of flag: a source is
missing or unavailable, two records conflict (a differing amount or status), or all three agree. It never
chooses which lookups to run, never interprets a record, never resolves a conflict and never fills a gap
(ADR 0007). The same reference always gives the same evidence, so an officer can audit it.
Any wording comes from fixed templates. Standard library only.
"""
from dataclasses import dataclass, field
from typing import Optional

from . import apilog
from .lookup import INVALID_REFERENCE, MISSING, SIMULATED_FAILURE, SUCCESS, SYSTEMS, UNAVAILABLE, MockBanking

SYSTEM_LABELS = {"core_banking": "Core banking", "upi_switch": "UPI switch", "npci_status": "NPCI status"}


@dataclass
class Evidence:
    txn_ref: Optional[str]
    lookups: dict                                   # system -> {status, record, looked_up_at, source_id, evidence_id, message}
    evidence_ids: list = field(default_factory=list)
    missing_sources: list = field(default_factory=list)       # looked up fine, no record there
    unavailable_sources: list = field(default_factory=list)   # the system did not respond
    invalid_reference: bool = False
    conflicts: list = field(default_factory=list)   # {"code", "detail", "evidence_ids"}
    agree: bool = False                             # all three found and nothing conflicts
    facts: dict = field(default_factory=dict)       # plain values copied from records, no interpretation
    summary: list = field(default_factory=list)     # fixed-template lines for the officer

    @property
    def complete(self) -> bool:
        return not (self.missing_sources or self.unavailable_sources or self.invalid_reference)

    @property
    def needs_human(self) -> bool:
        """True when code alone shows the evidence cannot settle the case."""
        return not self.complete or bool(self.conflicts)

    def to_dict(self) -> dict:
        return {"txn_ref": self.txn_ref, "lookups": self.lookups, "evidence_ids": self.evidence_ids,
                "missing_sources": self.missing_sources, "unavailable_sources": self.unavailable_sources,
                "invalid_reference": self.invalid_reference, "conflicts": self.conflicts, "agree": self.agree,
                "facts": self.facts, "summary": self.summary}


def _lookup_dict(result) -> dict:
    return {"status": result.status, "record": result.record, "looked_up_at": result.looked_up_at,
            "source_id": result.source_id, "evidence_id": result.evidence_id, "message": result.message}


def _record(lookups: dict, system: str) -> Optional[dict]:
    found = lookups.get(system)
    return found["record"] if found and found["status"] == SUCCESS else None


def gather_evidence(txn_ref, banking: Optional[MockBanking] = None) -> Evidence:
    banking = banking or MockBanking()
    ref = txn_ref if isinstance(txn_ref, str) else None
    results = banking.all_systems(ref)
    for system, found in results.items():
        apilog.record(found.call or {"kind": "local", "system": system, "method": None, "path": f"data/mock/{system}.json",
                                     "status": None, "outcome": found.status, "latency_ms": None, "at": found.looked_up_at,
                                     "transport": "local_file", "response": None})
    lookups = {system: _lookup_dict(results[system]) for system in SYSTEMS}
    ev = Evidence(txn_ref=ref, lookups=lookups)
    ev.evidence_ids = [l["evidence_id"] for l in lookups.values() if l["evidence_id"]]
    ev.invalid_reference = any(l["status"] == INVALID_REFERENCE for l in lookups.values())
    ev.missing_sources = [s for s, l in lookups.items() if l["status"] == MISSING]
    ev.unavailable_sources = [s for s, l in lookups.items() if l["status"] in (SIMULATED_FAILURE, UNAVAILABLE)]

    core, switch, npci = (_record(lookups, s) for s in SYSTEMS)
    if core and switch and core.get("debit_amount") != switch.get("amount"):
        ev.conflicts.append({"code": "amount_mismatch",
                             "detail": f"core banking debit {core.get('debit_amount')} differs from UPI switch amount {switch.get('amount')}",
                             "evidence_ids": [core["evidence_id"], switch["evidence_id"]]})
    if switch and npci and switch.get("status") != npci.get("npci_status"):
        ev.conflicts.append({"code": "status_mismatch",
                             "detail": f"UPI switch status {switch.get('status')} differs from NPCI status {npci.get('npci_status')}",
                             "evidence_ids": [switch["evidence_id"], npci["evidence_id"]]})
    ev.agree = bool(core and switch and npci) and not ev.conflicts

    if core:
        ev.facts.update(transaction_date=(core.get("debit_timestamp") or "")[:10] or None,
                        debit_amount=core.get("debit_amount"), debit_status=core.get("debit_status"),
                        reversal_status=core.get("reversal_status"),
                        reversal_date=(core.get("reversal_timestamp") or "")[:10] or None)
    if switch:
        ev.facts.update(switch_status=switch.get("status"), switch_amount=switch.get("amount"),
                        response_code=switch.get("response_code"), payee_vpa=switch.get("payee_vpa"))
    if npci:
        ev.facts.update(npci_status=npci.get("npci_status"), settlement_status=npci.get("settlement_status"))

    for system in SYSTEMS:
        look = lookups[system]
        label = SYSTEM_LABELS[system]
        if look["status"] == SUCCESS:
            ev.summary.append(f"{label}: record found ({look['evidence_id']}).")
        elif look["status"] == MISSING:
            ev.summary.append(f"{label}: no record for this reference.")
        elif look["status"] == SIMULATED_FAILURE:
            ev.summary.append(f"{label}: the system did not respond.")
        elif look["status"] == UNAVAILABLE:
            ev.summary.append(f"{label}: unavailable, {look['message']}. Whether a record exists is not known.")
        else:
            ev.summary.append(f"{label}: the reference is not in a valid format.")
    for conflict in ev.conflicts:
        ev.summary.append(f"Conflict: {conflict['detail']}.")
    if ev.agree:
        ev.summary.append("The three records agree on amount and status.")
    return ev

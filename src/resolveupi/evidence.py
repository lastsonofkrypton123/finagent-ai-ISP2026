"""Evidence module: deterministic, no model (ADR 0009, adopted by Rudra; pending Aryan and Ahmad).

For one transaction reference it always runs the same three read-only lookups (core banking,
UPI switch, NPCI status), in the same order, and returns what they say side by side with
code-computed flags: which records are present, which are not, and whether the amounts and
statuses agree. It never chooses which lookups to run, never interprets what the records
mean (that is the Decision step), and never resolves a conflict or fills a gap (ADR 0007).
The officer-facing summary comes from fixed templates, so the same case always gives the
same evidence. It cannot change a record or move money and never reads ground-truth labels.
"""
from dataclasses import dataclass, field
from typing import Optional

from .lookup import SUCCESS, SYSTEMS, LookupResult, MockBanking

SYSTEM_LABELS = {"core_banking": "Core banking", "upi_switch": "UPI switch", "npci_status": "NPCI status"}


@dataclass(frozen=True)
class Evidence:
    txn_ref: str
    lookups: dict                 # system -> LookupResult, exactly as returned
    present: list                 # systems whose lookup succeeded
    unavailable: dict             # system -> lookup status, for every system that did not succeed
    amount_conflict: bool         # core banking debit amount differs from the switch amount
    status_conflict: bool         # switch status differs from NPCI status
    evidence_ids: list            # evidence IDs of found records only; a missing record has none
    summary: list = field(default_factory=list)  # fixed-template lines for the officer

    @property
    def complete_and_consistent(self) -> bool:
        return not self.unavailable and not self.amount_conflict and not self.status_conflict

    def to_dict(self) -> dict:
        """Plain data (for logging, the case view or a model prompt). Lookup results are expanded."""
        return {
            "txn_ref": self.txn_ref,
            "lookups": {s: {"status": r.status, "record": r.record, "evidence_id": r.evidence_id,
                            "source_id": r.source_id, "looked_up_at": r.looked_up_at, "message": r.message}
                        for s, r in self.lookups.items()},
            "present": list(self.present),
            "unavailable": dict(self.unavailable),
            "flags": {"amount_conflict": self.amount_conflict, "status_conflict": self.status_conflict,
                      "complete_and_consistent": self.complete_and_consistent},
            "evidence_ids": list(self.evidence_ids),
            "summary": list(self.summary),
        }


def _record(result: LookupResult) -> Optional[dict]:
    return result.record if result.status == SUCCESS else None


def build_evidence(txn_ref: str, lookups: dict) -> Evidence:
    """Flags and summary from lookup results already in hand (system name -> LookupResult).
    Pure function: no I/O, same input, same output."""
    records = {s: _record(lookups[s]) for s in SYSTEMS}
    present = [s for s in SYSTEMS if records[s] is not None]
    unavailable = {s: lookups[s].status for s in SYSTEMS if records[s] is None}
    cbs, sw, npci = (records[s] for s in SYSTEMS)
    # A flag is raised only when both sides are present and differ; a gap is not a conflict.
    amount_conflict = bool(cbs and sw and cbs.get("debit_amount") != sw.get("amount"))
    status_conflict = bool(sw and npci and sw.get("status") != npci.get("npci_status"))
    evidence_ids = [records[s]["evidence_id"] for s in SYSTEMS if records[s] and records[s].get("evidence_id")]

    summary = []
    for s in SYSTEMS:
        if records[s] is None:
            summary.append(f"{SYSTEM_LABELS[s]}: no usable record ({lookups[s].status}). It cannot be cited as evidence.")
        else:
            summary.append(f"{SYSTEM_LABELS[s]}: record found ({records[s]['evidence_id']}).")
    if amount_conflict:
        summary.append(f"Amounts differ: core banking debit {cbs.get('debit_amount')} vs UPI switch {sw.get('amount')}.")
    elif cbs and sw:
        summary.append("Amounts agree between core banking and the UPI switch.")
    if status_conflict:
        summary.append(f"Statuses differ: UPI switch {sw.get('status')} vs NPCI {npci.get('npci_status')}.")
    elif sw and npci:
        summary.append("Status agrees between the UPI switch and NPCI.")
    return Evidence(txn_ref, dict(lookups), present, unavailable, amount_conflict, status_conflict,
                    evidence_ids, summary)


def gather_evidence(txn_ref: str, banking: MockBanking) -> Evidence:
    """Run all three lookups for one reference and build the evidence."""
    return build_evidence(txn_ref, banking.all_systems(txn_ref))

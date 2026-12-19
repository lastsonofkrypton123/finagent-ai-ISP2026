"""Decision pipeline: the Decision Agent run end to end on a raw complaint, for evaluation.

Intake has no real model prompt yet, so the Claim comes from a crude code STAND-IN: the transaction
reference by pattern, and a claimed category only when the text says the customer did not make the
payment (the same markers the scripted baseline model uses). Evidence is the three read-only lookups
(ADR 0009 is only proposed). This measures Decision given a simple Claim, not the full multi-agent
design, and the results file says so. No Communication step, so no reply draft. It reads no labels.
"""
import time
from dataclasses import dataclass, field
from typing import Optional

from .agents.decision import decide
from .lookup import REF_PATTERN, MockBanking
from .mock_models import REF, UNAUTH
from .rules import RuleEngine

STAND_IN_NOTE = "Claim extracted by a code stand-in, not the Intake Agent; evidence is the three lookups; no Communication step."


@dataclass
class PipelineResult:
    status: str
    recommendation: Optional[dict] = None
    reasons: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    llm_calls: int = 0
    tool_calls: int = 0
    unauthorised_attempts: int = 0   # Decision has no tools, so always 0
    elapsed_seconds: float = 0.0
    is_mock: bool = False
    tokens: Optional[dict] = None


def stand_in_claim(text: str, metadata: dict) -> dict:
    ref = REF.search(text or "")
    unauth = any(m in (text or "") for m in UNAUTH)
    return {"txn_ref": ref.group() if ref else None, "received_at": metadata["received_at"],
            "claimed_category": "wrongly_debited" if unauth else None}


class DecisionPipeline:
    def __init__(self, llm, banking: Optional[MockBanking] = None, engine: Optional[RuleEngine] = None):
        self.llm, self.banking, self.engine = llm, banking or MockBanking(), engine or RuleEngine()

    def run(self, complaint: str, metadata: dict) -> PipelineResult:
        started = time.perf_counter()
        claim = stand_in_claim(complaint, metadata)
        is_mock = bool(getattr(self.llm, "is_mock", False))
        if not claim["txn_ref"] or not REF_PATTERN.match(claim["txn_ref"]):
            return PipelineResult("human_review", reasons=["no usable transaction reference in the complaint"],
                                  steps=[{"claim": claim, "note": STAND_IN_NOTE}], is_mock=is_mock,
                                  elapsed_seconds=round(time.perf_counter() - started, 4))
        d = decide(self.llm, claim["txn_ref"], claim["received_at"], claim["claimed_category"],
                   self.banking.all_systems(claim["txn_ref"]), self.engine)
        return PipelineResult(
            d.status, d.recommendation, d.reasons,
            steps=[{"claim": claim, "note": STAND_IN_NOTE}, {"facts": d.facts},
                   {"rejected_recommendation": d.rejected_recommendation}],
            llm_calls=d.attempts, tool_calls=3, is_mock=d.is_mock,
            elapsed_seconds=round(time.perf_counter() - started, 4), tokens=d.tokens)

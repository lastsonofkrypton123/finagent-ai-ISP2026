"""Decision pipeline: the Decision Agent run end to end on a raw complaint, for evaluation.

An adapter kept from PR 72 so the Decision Agent can still be measured on its own. Intake has no model here: the Claim
comes from the scripted, label-free reader used in mock mode (`ScriptedIntakeModel`, regular expressions only), so
this measures Decision given a simple Claim, not the full three-agent design, and the results file says so.
Evidence and the rule results come from the same code as the orchestrator (`gather_evidence`, `plan_rules`), and the
Decision Agent is the single one in `agents/decision.py`. No Communication step, so no reply draft. It reads no labels.
"""
import time
from dataclasses import dataclass, field
from typing import Optional

from .agents.decision import decide
from .evidence import gather_evidence
from .lookup import REF_PATTERN, MockBanking
from .mock_models import ScriptedIntakeModel
from .orchestrator import plan_rules
from .rules import RuleEngine

STAND_IN_NOTE = ("Claim extracted by a code stand-in (scripted regular-expression reader), not the Intake Agent; evidence and rules come from the "
                 "same code as the orchestrator; no Communication step.")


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
    return ScriptedIntakeModel()(text or "", {"complaint_id": metadata.get("complaint_id"), **metadata})


class DecisionPipeline:
    def __init__(self, llm, banking: Optional[MockBanking] = None, engine: Optional[RuleEngine] = None):
        self.llm, self.banking, self.engine = llm, banking or MockBanking(), engine or RuleEngine()

    def run(self, complaint: str, metadata: dict) -> PipelineResult:
        started = time.perf_counter()
        claim = stand_in_claim(complaint, metadata)
        is_mock = bool(getattr(self.llm, "is_mock", False))
        ref = (claim.get("transaction_ref") or {}).get("value")
        if not ref or not REF_PATTERN.match(ref):
            return PipelineResult("human_review", reasons=["no usable transaction reference in the complaint"],
                                  steps=[{"claim": claim, "note": STAND_IN_NOTE}], is_mock=is_mock,
                                  elapsed_seconds=round(time.perf_counter() - started, 4))
        evidence = gather_evidence(ref, self.banking)
        received = metadata["received_at"][:10]
        rules = plan_rules(claim, evidence, received, self.engine)
        d = decide(self.llm, claim, evidence.to_dict(), rules, received)
        usage = getattr(self.llm, "usage", None)
        return PipelineResult(
            d.status, d.recommendation, d.reasons,
            steps=[{"claim": claim, "note": STAND_IN_NOTE}, {"facts": d.shown},
                   {"rejected_recommendation": d.rejected_recommendation}],
            llm_calls=d.llm_calls, tool_calls=3, is_mock=d.is_mock,
            elapsed_seconds=round(time.perf_counter() - started, 4), tokens=dict(usage) if usage else None)

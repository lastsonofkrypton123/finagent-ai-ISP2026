"""Orchestrator: plain code that runs one complaint through Intake, Evidence and Decision (ADR 0009).

    complaint -> Intake (AI) -> Claim -> Evidence (code: the three lookups) -> Decision (AI) -> recommendation

The orchestrator makes the routing decisions, not a model. Intake never sees records and Decision
never sees the complaint text. The transaction reference Intake extracted (and quote-checked) is the
only thing passed to Evidence. Anything that cannot be trusted stops at human review: an Intake
claim that failed its checks or was routed to a human, a reference that is not in the expected
format, or a Decision answer that failed its checks. Missing or conflicting records are not a stop
here: Evidence reports them and Decision must escalate them (ADR 0007). The orchestrator moves no
money, sends nothing and reads no labels. No Communication step yet, so no reply draft.
"""
import time
from dataclasses import dataclass, field
from typing import Optional

from .agents.decision import decide
from .agents.intake import ModelCall, process_complaint
from .evidence import gather_evidence
from .lookup import REF_PATTERN, MockBanking
from .rules import RuleEngine


@dataclass
class OrchestratorResult:
    status: str                          # "recommendation" or "human_review"
    stopped_at: Optional[str] = None     # "intake", "evidence" or "decision" when status is human_review
    recommendation: Optional[dict] = None
    reasons: list = field(default_factory=list)
    intake: Optional[object] = None      # IntakeResult
    evidence: Optional[dict] = None      # Evidence.to_dict()
    decision: Optional[object] = None    # DecisionResult
    steps: list = field(default_factory=list)
    llm_calls: int = 0
    tool_calls: int = 0                  # read-only lookups run
    unauthorised_attempts: int = 0       # Intake and Decision have no tools, so always 0
    elapsed_seconds: float = 0.0
    is_mock: bool = False                # mock results must stay out of evaluation
    tokens: Optional[dict] = None        # input and output tokens over both model clients, where counted


class Orchestrator:
    def __init__(self, intake_model_call: ModelCall, decision_llm, banking: Optional[MockBanking] = None,
                 engine: Optional[RuleEngine] = None, intake_llm=None):
        """`intake_llm` is only used to count Intake's tokens; pass the client behind `intake_model_call`."""
        self.intake_model_call, self.decision_llm = intake_model_call, decision_llm
        self._clients = [c for i, c in enumerate([intake_llm, decision_llm])
                         if c is not None and getattr(c, "usage", None) is not None
                         and all(c is not d for d in [intake_llm, decision_llm][:i])]
        self.banking, self.engine = banking or MockBanking(), engine or RuleEngine()

    def run(self, complaint: str, metadata: dict) -> OrchestratorResult:
        started = time.perf_counter()
        before = [dict(c.usage) for c in self._clients]
        intake = process_complaint(complaint, metadata, self.intake_model_call)
        result = OrchestratorResult("human_review", intake=intake, llm_calls=intake.attempts,
                                    is_mock=intake.is_mock or bool(getattr(self.decision_llm, "is_mock", False)))
        result.steps.append({"step": "intake", "status": intake.status, "attempts": intake.attempts,
                             "log": list(intake.log)})

        def stop(where, reasons):
            result.stopped_at, result.reasons = where, list(reasons)
            result.tokens = self._tokens(before)
            result.elapsed_seconds = round(time.perf_counter() - started, 4)
            return result

        if intake.status != "to_evidence":
            return stop("intake", intake.reasons)
        ref = (intake.claim.get("transaction_ref") or {}).get("value")
        if not isinstance(ref, str) or not REF_PATTERN.match(ref):
            return stop("evidence", [f"transaction reference {ref!r} is not in the expected format; "
                                     "no lookups were run"])

        evidence = gather_evidence(ref, self.banking)
        result.evidence, result.tool_calls = evidence.to_dict(), len(evidence.lookups)
        result.steps.append({"step": "evidence", "txn_ref": ref, "flags": result.evidence["flags"],
                             "unavailable": dict(evidence.unavailable), "summary": list(evidence.summary)})

        category = (intake.claim.get("claimed_category") or {}).get("value")
        decision = decide(self.decision_llm, ref, metadata["received_at"], category, evidence.lookups, self.engine)
        result.decision, result.is_mock = decision, result.is_mock or decision.is_mock
        result.llm_calls += decision.attempts
        result.steps.append({"step": "decision", "status": decision.status, "attempts": decision.attempts})
        if decision.status != "recommendation":
            return stop("decision", decision.reasons)
        result.status, result.recommendation = "recommendation", decision.recommendation
        result.tokens = self._tokens(before)
        result.elapsed_seconds = round(time.perf_counter() - started, 4)
        return result

    def _tokens(self, before):
        if not self._clients:
            return None
        return {k: sum(c.usage.get(k, 0) - b.get(k, 0) for c, b in zip(self._clients, before))
                for k in ("input_tokens", "output_tokens")}

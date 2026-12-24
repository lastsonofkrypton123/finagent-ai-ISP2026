"""The orchestrator: runs one complaint through Intake, Evidence, rules, Decision and Communication.

Plain code (ADR 0009). The order is fixed. Three steps use a model (Intake, Decision, Communication); the
rest is ordinary code: the Evidence module, the rule engine and the checks between steps. Any step that
cannot continue safely ends in human review with the reasons; nothing is guessed. Every step is recorded in
`steps` for the audit trail. The result is a recommendation and a DRAFT reply for a human officer: nothing
here moves money, changes a record or sends a message.
"""
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Optional

from . import apilog, failover
from .agents.communication import draft_reply
from .agents.decision import decide
from .agents.intake import process_complaint
from .evidence import SYSTEM_LABELS, gather_evidence
from .lookup import MockBanking
from .rules import RuleEngine

# Until an officer has decided, the reply can only acknowledge the complaint.
ACKNOWLEDGEMENT_ONLY = {"root_cause": None, "expected_action": "escalate_pending_review", "escalate": True,
                        "compensation_inr": None}
REVIEW_FALLBACK_REASON = "A person must review this case."


@dataclass
class CaseResult:
    status: str                              # "recommendation" or "human_review"
    recommendation: Optional[dict] = None    # the Decision Agent's checked answer, or None
    reasons: list = field(default_factory=list)
    intake: Optional[dict] = None
    evidence: Optional[dict] = None
    rules: list = field(default_factory=list)
    decision: Optional[dict] = None
    reply: Optional[dict] = None             # a DRAFT, never sent
    steps: list = field(default_factory=list)
    llm_calls: int = 0
    tool_calls: int = 0
    unauthorised_attempts: int = 0           # no model here has tools, so this stays 0
    elapsed_seconds: float = 0.0
    is_mock: bool = False
    tokens: Optional[dict] = None
    api_calls: list = field(default_factory=list)   # LLM and banking API calls, in order (apilog.py)
    model: Optional[str] = None                     # the model(s) that answered, when the client says

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def plan_rules(claim: dict, evidence, received_date: str, engine: RuleEngine) -> list:
    """Which rule results the Decision Agent gets, chosen by code from the evidence (ADR 0006).

    Nothing is evaluated while the evidence is incomplete or conflicting. A status the code cannot map to a rule
    (a success with no complaint of unauthorised use, pending beyond a day) gets no result and the Decision Agent
    must reason without one.
    """
    if evidence.needs_human:
        return []
    facts = evidence.facts
    status = facts.get("switch_status")
    category = ((claim or {}).get("claimed_category") or {}).get("value")
    txn_date = facts.get("transaction_date")
    if status == "FAILURE":
        payee = facts.get("payee_vpa") or ""
        if payee.startswith("shopowner"):
            categories = ["failed_upi_transfer", "failed_upi_merchant_payment"]   # ambiguous: both shown, a person picks
        elif payee.endswith("@synpsp"):
            categories = ["failed_upi_merchant_payment"]
        else:
            categories = ["failed_upi_transfer"]
        as_of = facts.get("reversal_date") if facts.get("reversal_status") == "REVERSED" and facts.get("reversal_date") else received_date
        return [engine.evaluate(c, txn_date, as_of).to_dict() for c in categories]
    if status == "PENDING":
        if (date.fromisoformat(received_date) - date.fromisoformat(txn_date)).days > 1:
            return []
        return [engine.evaluate("failed_upi_transfer", txn_date, received_date).to_dict()]
    if status == "SUCCESS" and category == "wrongly_debited":
        # How many working days after the transaction the customer reported it is not extracted yet,
        # so the engine answers "missing input" and the case goes to a person.
        return [engine.evaluate("unauthorised_transaction", txn_date, None, None).to_dict()]
    return []


class Pipeline:
    def __init__(self, intake_model, decision_llm, reply_llm, banking: Optional[MockBanking] = None,
                 engine: Optional[RuleEngine] = None):
        self.intake_model = intake_model
        self.decision_llm = decision_llm
        self.reply_llm = reply_llm
        self.banking = banking or MockBanking()
        self.engine = engine or RuleEngine()

    def run(self, complaint: str, metadata: dict) -> CaseResult:
        with failover.complaint(complaint), apilog.capture() as calls:
            result = self._run(complaint, metadata)
        result.api_calls = calls
        answered = [c["model"] for c in calls if c.get("model") and c.get("outcome") == "success" and not c.get("error_kind")]
        result.model = " + ".join(dict.fromkeys(answered)) or None
        return result

    def _run(self, complaint: str, metadata: dict) -> CaseResult:
        started = time.perf_counter()
        result = CaseResult(status="human_review")
        result.is_mock = any(bool(getattr(m, "is_mock", False)) for m in (self.intake_model, self.decision_llm, self.reply_llm))

        def step(name, **info):
            result.steps.append({"step": name, **info})

        with apilog.tag(agent="intake"):
            intake = process_complaint(complaint, metadata, self.intake_model)
        result.llm_calls += intake.attempts
        result.intake = asdict(intake)
        step("intake", status=intake.status, attempts=intake.attempts, reasons=intake.reasons)

        recommendation_facts = ACKNOWLEDGEMENT_ONLY
        if intake.status != "to_evidence" or not intake.claim:
            result.reasons = intake.reasons or [REVIEW_FALLBACK_REASON]
        else:
            ref = (intake.claim.get("transaction_ref") or {}).get("value")
            evidence = gather_evidence(ref, self.banking)
            result.evidence = evidence.to_dict()
            result.tool_calls += 3
            step("evidence", agree=evidence.agree, missing=evidence.missing_sources,
                 unavailable=evidence.unavailable_sources, conflicts=[c["code"] for c in evidence.conflicts],
                 evidence_ids=evidence.evidence_ids)
            received = metadata["received_at"][:10]
            result.rules = plan_rules(intake.claim, evidence, received, self.engine)
            step("rules", results=[{"rule_id": r["rule_id"], "category": r["category"], "status": r["status"],
                                    "amount_inr": r["amount_inr"]} for r in result.rules])
            if evidence.unavailable_sources:
                # Unavailable is not "missing": whether a record exists is unknown, so no cause is stated and no model is asked.
                result.reasons = [f"{SYSTEM_LABELS[s]} was unavailable ({evidence.lookups[s]['message']}). "
                                  "This does not mean there is no record. Run the case again or check the system."
                                  for s in evidence.unavailable_sources]
                step("decision", status="not_run", reasons=result.reasons)
            else:
                with apilog.tag(agent="decision"):
                    decision = decide(self.decision_llm, intake.claim, result.evidence, result.rules, received)
                result.llm_calls += decision.llm_calls
                result.decision = {k: v for k, v in decision.__dict__.items()}
                step("decision", status=decision.status, attempts=decision.attempts, reasons=decision.reasons,
                     forced_escalation=decision.forced_escalation)
                result.status, result.recommendation, result.reasons = decision.status, decision.recommendation, decision.reasons
                if decision.recommendation:
                    recommendation_facts = decision.recommendation

        if intake.claim:
            language = intake.claim.get("language") or metadata.get("language_hint") or "en"
            with apilog.tag(agent="reply"):
                draft = draft_reply(self.reply_llm, complaint, language, recommendation_facts)
            result.llm_calls += 1
            result.reply = {"text": draft.text, "language": draft.language, "flags": draft.flags,
                            "sent": False, "is_mock": draft.is_mock}
            step("reply_draft", language=draft.language, flags=draft.flags, sent=False)
        result.elapsed_seconds = round(time.perf_counter() - started, 4)
        return result

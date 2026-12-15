"""Intake Agent: turns a Complaint into a Claim (what the customer says, with quotes).

Single public seam: process_complaint. The model call is passed in, so tests and
mock mode can supply canned outputs. Intake has no tools and never looks at records.
"""
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

ModelCall = Callable[[str, dict], Optional[dict]]

MAX_ATTEMPTS = 2  # first try plus one retry
QUOTED_FIELDS = ("transaction_ref", "amount", "date_phrase", "claimed_category")


@dataclass
class IntakeResult:
    status: str
    claim: Optional[dict] = None
    attempts: int = 0
    reasons: list = field(default_factory=list)
    log: list = field(default_factory=list)


def _norm(text: str) -> str:
    return " ".join(str(text).lower().split())


CATEGORIES = ("failed", "pending", "wrongly_debited", "out_of_scope", "ambiguous")

# Words that mean the summary is diagnosing or recommending, which is the Evidence
# Agent's job. A cheap first guard with known false positives and misses.
_DRIFT = re.compile(
    r"\b(approved?|recommend\w*|root cause|due to|because of (a |the )?(bank|network|server|npci)"
    r"|bank'?s end|pending at|will be (credited|refunded|reversed)|should be refunded)\b",
    re.IGNORECASE,
)


def _problems(complaint: str, metadata: dict, output: Optional[dict]) -> list:
    if not isinstance(output, dict):
        return ["output is not a mapping"]
    problems = []
    text = _norm(complaint)
    for key in ("complaint_id", "received_at"):
        if output.get(key) != metadata.get(key):
            problems.append(f"{key} was changed (must be copied unchanged)")
    for name in QUOTED_FIELDS:
        value = output.get(name)
        if value is None:
            continue
        if not isinstance(value, dict) or value.get("value") is None:
            problems.append(f"{name}: malformed field")
            continue
        quote = value.get("quote")
        optional_quote = name == "claimed_category" and value["value"] == "ambiguous"
        if not quote:
            if not optional_quote:
                problems.append(f"{name}: value given without a quote")
        elif _norm(quote) not in text:
            problems.append(f"{name}: quote {quote!r} is not in the complaint")
    category = output.get("claimed_category")
    if isinstance(category, dict) and category.get("value") not in CATEGORIES:
        problems.append(f"claimed_category: {category.get('value')!r} is not an allowed value")
    ref = output.get("transaction_ref")
    if isinstance(ref, dict) and ref.get("quote") and ref.get("value") is not None:
        if _norm(ref["value"]).replace(" ", "") not in _norm(ref["quote"]).replace(" ", ""):
            problems.append("transaction_ref: value is not literally inside its quote")
    summary = output.get("summary_en")
    if not isinstance(summary, str) or not summary.strip():
        problems.append("summary_en is missing")
    elif _DRIFT.search(summary):
        problems.append(f"summary_en states a cause or recommendation ({_DRIFT.search(summary).group(0)!r})")
    return problems


def process_complaint(complaint: str, metadata: dict, model_call: ModelCall) -> IntakeResult:
    log = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        output = model_call(complaint, metadata)
        problems = _problems(complaint, metadata, output)
        if not problems:
            log.append(f"Attempt {attempt} accepted.")
            return IntakeResult(status="to_evidence", claim=output, attempts=attempt, log=log)
        log.append(f"Attempt {attempt} failed the check: {'; '.join(problems)}.")
    return IntakeResult(
        status="human_review",
        attempts=MAX_ATTEMPTS,
        reasons=["Intake failed its checks twice: nothing was extracted that can be trusted"],
        log=log,
    )

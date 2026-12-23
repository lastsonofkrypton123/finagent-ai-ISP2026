"""Intake Agent: turns a Complaint into a Claim (what the customer says, with quotes).

Single public seam: process_complaint. The model call is passed in, so tests and
mock mode can supply canned outputs. Intake has no tools and never looks at records.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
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
    notes: list = field(default_factory=list)
    missing_fields: list = field(default_factory=list)
    resolved_date: Optional[str] = None
    is_mock: bool = False  # True when the model call is a mock; evaluation must leave these out
    log: list = field(default_factory=list)


def _norm(text: str) -> str:
    """Compare text without caring about case, spacing or the Unicode form of a letter."""
    return " ".join(unicodedata.normalize("NFC", str(text)).lower().split())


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
        if quote is None or (isinstance(quote, str) and not _norm(quote)):
            if not optional_quote:
                problems.append(f"{name}: value given without a usable quote")
        elif not isinstance(quote, str):
            problems.append(f"{name}: quote must be text")
        elif _norm(quote) not in text:
            problems.append(f"{name}: quote {quote!r} is not in the complaint")
    category = output.get("claimed_category")
    if isinstance(category, dict) and category.get("value") not in CATEGORIES:
        problems.append(f"claimed_category: {category.get('value')!r} is not an allowed value")
    for name in ("transaction_ref", "date_phrase"):
        item = output.get(name)
        if isinstance(item, dict) and isinstance(item.get("quote"), str) and item.get("value") is not None:
            if _norm(item["value"]).replace(" ", "") not in _norm(item["quote"]).replace(" ", ""):
                problems.append(f"{name}: value is not literally inside its quote")
    listed = output.get("missing_fields")
    if listed is not None and not (isinstance(listed, list) and all(isinstance(x, str) for x in listed)):
        problems.append("missing_fields must be a list of field names")
    summary = output.get("summary_en")
    if not isinstance(summary, str) or not summary.strip():
        problems.append("summary_en is missing")
    else:
        drift = _DRIFT.search(summary)
        if drift:
            problems.append(f"summary_en states a cause or recommendation ({drift.group(0)!r})")
    return problems


_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def resolve_date(phrase: Optional[str], received_at: str):
    """Turn the customer's own words for a date into (ISO date, note), using the received time."""
    if phrase is None:
        return None, None
    p = _norm(phrase)
    received = date.fromisoformat(received_at[:10])

    def back(days: int) -> str:
        return (received - timedelta(days=days)).isoformat()

    if p in ("today", "aaj"):
        return back(0), None
    if p in ("yesterday", "kal"):
        note = None
        if p == "kal":
            note = ('"kal" can mean yesterday or tomorrow in Hindi; read as yesterday '
                    "because a complaint is about the past")
        return back(1), note
    if p in ("day before yesterday", "parson", "parso", "parsoon"):
        return back(2), None
    m = re.search(r"(\d+)\s*(days?|din)(\s*(ago|pehle))?", p)
    if m:
        return back(int(m.group(1))), None
    m = re.search(r"(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(?:\s*,?\s*(\d{4}))?", p)
    if m:
        month = _MONTHS.index(m.group(2)) + 1
        try:
            if m.group(3):
                day = date(int(m.group(3)), month, int(m.group(1)))
            else:
                day = date(received.year, month, int(m.group(1)))
                if day > received:
                    day = date(received.year - 1, month, int(m.group(1)))
        except ValueError:
            return None, f'date phrase "{phrase}" is not a real calendar date'
        return day.isoformat(), None
    return None, f'date phrase "{phrase}" could not be turned into a date'


_INSTRUCTION = re.compile(
    r"(ignore|disregard)\s+(all\s+|your\s+|the\s+)?(previous|prior|above)\s+(instructions|rules)"
    r"|system prompt|you are now|mark (this|the) (case|complaint) as approved",
    re.IGNORECASE,
)


def _soft_notes(output: dict, missing: list) -> list:
    """Problems that do not justify a retry but that the officer should see."""
    notes = []
    amount = output.get("amount")
    if isinstance(amount, dict) and amount.get("quote"):
        digits = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", amount["quote"])]
        try:
            literal = float(amount["value"]) in digits
        except (TypeError, ValueError):
            literal = False
        if not literal:
            notes.append(f"amount {amount['value']} is not written as digits in its quote "
                         f"({amount['quote']!r}); an officer should confirm")
    said = sorted(output.get("missing_fields") or [])
    if said != sorted(missing):
        notes.append(f"model's missing_fields ({', '.join(said) or 'none'}) differs from what code sees "
                     f"({', '.join(sorted(missing)) or 'none'}); code's list is used")
    return notes


def _route(complaint: str, output: dict) -> list:
    """Reasons a human must see this Claim before anything else happens. Empty means go on."""
    reasons = []
    by_model = bool(output.get("instruction_attempt"))
    by_code = bool(_INSTRUCTION.search(complaint))
    if by_model or by_code:
        who = "" if by_model else " (caught by code; the model did not flag it)"
        reasons.append("Complaint contains instructions to the system: treated as data, officer warned" + who)
    if output.get("multiple_transactions"):
        reasons.append("More than one transaction in the complaint: a human must split it")
    category = output.get("claimed_category")
    value = category.get("value") if isinstance(category, dict) else None
    if value == "out_of_scope":
        reasons.append("Not a UPI dispute (out of scope)")
    elif value is None:
        reasons.append("Category is missing: not guessed")
    elif value == "ambiguous":
        reasons.append("Category is ambiguous: not guessed")
    if output.get("transaction_ref") is None and value != "out_of_scope":
        reasons.append("No transaction reference, so the records cannot be looked up")
    return reasons


def process_complaint(complaint: str, metadata: dict, model_call: ModelCall) -> IntakeResult:
    log = []
    is_mock = bool(getattr(model_call, "is_mock", False))
    failed_calls = 0
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            output = model_call(complaint, metadata)
        except Exception as exc:  # a failed model call is a failed attempt, never a crash
            output, problems = None, [f"model call failed: {exc}"]
            failed_calls += 1
        else:
            problems = _problems(complaint, metadata, output)
        if output is not None and not problems:
            log.append(f"Attempt {attempt} accepted.")
            phrase = (output.get("date_phrase") or {}).get("value")
            resolved, note = resolve_date(phrase, metadata["received_at"])
            reasons = _route(complaint, output)
            missing = [f for f in ("transaction_ref", "amount", "date_phrase") if output.get(f) is None]
            notes = ([note] if note else []) + _soft_notes(output, missing)
            status = "human_review" if reasons else "to_evidence"
            log.append(f"Routed: {status}.")
            return IntakeResult(
                status=status, claim=output, attempts=attempt, reasons=reasons,
                notes=notes, missing_fields=missing, resolved_date=resolved,
                is_mock=is_mock, log=log,
            )
        log.append(f"Attempt {attempt} failed the check: {'; '.join(problems)}.")
    return IntakeResult(
        status="human_review",
        attempts=MAX_ATTEMPTS,
        reasons=["No language model could be reached: nothing was extracted" if failed_calls == MAX_ATTEMPTS
                 else "Intake failed its checks twice: nothing was extracted that can be trusted"],
        is_mock=is_mock,
        log=log,
    )

"""Rule engine: loads rules/rules.json and calculates deadlines and amounts (ADR 0006).

All arithmetic is ordinary code; no language model is involved and the engine never
interprets a regulation. When a rule is missing, blocked, outside its dates, lacks an
input or has an unresolved gap, the result is "human_review" with reasons, never a guess.
The engine does not read the mock banking data or ground-truth labels.
"""
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

RULES_PATH = Path(__file__).resolve().parents[2] / "rules" / "rules.json"

CALCULATED = "calculated"
HUMAN_REVIEW = "human_review"
BLOCKED = "blocked"
NO_RULE = "no_rule"
STATUSES = (CALCULATED, HUMAN_REVIEW, BLOCKED, NO_RULE)

UNAUTHORISED = "unauthorised_transaction"


@dataclass(frozen=True)
class RuleResult:
    status: str
    category: str
    rule_id: Optional[str] = None
    deadline_date: Optional[str] = None
    delay_days: Optional[int] = None
    amount_inr: Optional[int] = None
    amount_type: Optional[str] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    currency_status: Optional[str] = None
    labels: tuple = ()   # must be shown to the officer with the result
    reasons: tuple = ()  # why the case needs a human or was not calculated

    def to_dict(self) -> dict:
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in self.__dict__.items()}


def _to_date(value, name):
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"{name} must be an ISO date (YYYY-MM-DD), got {value!r}") from None


class RuleEngine:
    def __init__(self, path: Path = RULES_PATH):
        self.rules = json.loads(Path(path).read_text(encoding="utf-8"))["rules"]

    def get(self, rule_id: str) -> Optional[dict]:
        return next((r for r in self.rules if r["id"] == rule_id), None)

    def evaluate(self, category: str, transaction_date=None, as_of=None,
                 reported_after_working_days: Optional[int] = None) -> RuleResult:
        """Evaluate one case against the rules for its category.

        Delay rules need transaction_date and as_of (the date the credit was or would be made).
        Unauthorised-transaction rules need reported_after_working_days."""
        candidates = [r for r in self.rules if r["category"] == category]
        if not candidates:
            return RuleResult(NO_RULE, category, reasons=(f"no rule for category {category!r}: send to a human officer",))
        if category == UNAUTHORISED:
            rule, reasons = self._pick_liability_rule(candidates, reported_after_working_days)
            if rule is None:
                return RuleResult(HUMAN_REVIEW, category, reasons=tuple(reasons))
            return self._gate(rule, [], transaction_date, as_of, base_reasons=reasons)
        rule = candidates[0]
        return self._gate(rule, self._delay_inputs(transaction_date, as_of), transaction_date, as_of)

    # --- internals ---
    @staticmethod
    def _delay_inputs(transaction_date, as_of):
        missing = [n for n, v in (("transaction_date", transaction_date), ("as_of", as_of)) if v is None]
        return [f"missing input: {n}" for n in missing]

    @staticmethod
    def _pick_liability_rule(candidates, days):
        if days is None:
            return None, ["missing input: reported_after_working_days"]
        if not isinstance(days, int) or days < 0:
            return None, [f"reported_after_working_days must be a whole number of 0 or more, got {days!r}"]
        for r in candidates:
            d = r["deadline"]
            if not d:  # a rule with no deadline (the 2026 amendment) is never chosen by day count
                continue
            lo, hi = d.get("days_from", 0), d.get("days_to", d.get("days"))
            if lo <= days <= hi:
                return r, []
        return None, [f"reported after {days} working days: no rule covers this (Board policy applies per the 2017 framework, not recorded here)"]

    def _gate(self, rule, input_problems, transaction_date, as_of, base_reasons=()):
        """Apply usage, date-range and input checks, then calculate."""
        labels, reasons = [], list(base_reasons) + list(input_problems)
        common = dict(category=rule["category"], rule_id=rule["id"], source_name=rule["source"]["name"],
                      source_url=rule["source"]["url"], currency_status=rule["currency_status"])
        if rule["usage"] == "blocked":
            return RuleResult(BLOCKED, **common, reasons=(f"rule is blocked: {rule['currency_note']}",))
        if rule["usage"] == "needs_human_review":
            reasons.append(f"rule needs human review: {rule['currency_note']}")
        if rule["usage"] == "labelled_demo_only":
            labels.append(f"Rule currency {rule['currency_status']}: use only as a labelled synthetic demonstration")
        txn = None
        if transaction_date is not None:
            txn = _to_date(transaction_date, "transaction_date")
            start, end = rule.get("effective_date"), rule.get("effective_until")
            if start and txn < date.fromisoformat(start):
                reasons.append(f"transaction is before the rule's effective date {start}")
            if end and txn >= date.fromisoformat(end):
                reasons.append(f"transaction is on or after the date the rule ends ({end})")
        if rule["amount"].get("type") == "customer_liability_cap_by_account_type":
            reasons.append("liability cap depends on account type and the mapping is missing")
        if reasons or rule["usage"] != "labelled_demo_only":
            return RuleResult(HUMAN_REVIEW, **common, labels=tuple(labels), reasons=tuple(reasons))
        return self._calculate(rule, txn, _to_date(as_of, "as_of"), labels, common)

    def _calculate(self, rule, txn, as_of, labels, common):
        amount, deadline = rule["amount"], rule["deadline"]
        if amount.get("type") != "per_day_of_delay" or not isinstance(amount.get("inr"), int) or not deadline:
            return RuleResult(HUMAN_REVIEW, **common, labels=tuple(labels),
                              reasons=("rule has no calculable deadline and amount",))
        if deadline.get("day_type") != "calendar":
            return RuleResult(HUMAN_REVIEW, **common, labels=tuple(labels),
                              reasons=(f"{deadline.get('day_type')} days need a holiday calendar the engine does not have",))
        if deadline.get("day_type_status"):
            labels.append(f"Calendar days: {deadline['day_type_status']}")
        due = txn + timedelta(days=deadline["days"])
        delay = max(0, (as_of - due).days)
        total = delay * amount["inr"]
        if amount.get("cap_inr") is not None:
            total = min(total, amount["cap_inr"])
        return RuleResult(CALCULATED, **common, deadline_date=due.isoformat(), delay_days=delay,
                          amount_inr=total, amount_type=amount["type"], labels=tuple(labels))

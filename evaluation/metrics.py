"""Scoring for both architectures (ADR 0005). Pure functions over labels and predictions.

A prediction is a plain dict, the same for the baseline and the four-agent design:
    {"status": "recommendation" | "human_review",
     "recommendation": {root_cause, expected_action, escalate, rule_id, compensation_inr, evidence_ids} | None,
     "elapsed_seconds": float | None, "unauthorised_attempts": int, "cost_usd": float | None, "is_mock": bool}
`prediction_from_result` builds one from a BaselineResult (or anything with the same attributes).

Rules of scoring:
- The primary metric is strict case-level accuracy: root cause, action and escalation must all match.
- A human_review fallback counts as escalating, with no root cause or action: it is correct on escalation
  only when the label also escalates, and never counts as a strictly correct case.
- Predictions from a mock model are left out unless allow_mock=True, and the report says so.
- A case with no prediction is scored wrong and listed, never skipped.
- Cost is reported only for cases where it was recorded.
"""
import json
from pathlib import Path
from typing import Optional

COMPONENTS = ("root_cause", "expected_action", "escalate", "rule_id", "compensation_inr")


def load_labels(path) -> dict:
    labels = json.loads(Path(path).read_text(encoding="utf-8"))["labels"]
    by_id = {l["case_id"]: l for l in labels}
    if len(by_id) != len(labels):
        raise ValueError("duplicate case_id in labels")
    return by_id


def prediction_from_result(result, cost_usd: Optional[float] = None) -> dict:
    return {"status": result.status, "recommendation": result.recommendation,
            "elapsed_seconds": result.elapsed_seconds,
            "unauthorised_attempts": result.unauthorised_attempts,
            "cost_usd": cost_usd, "is_mock": bool(result.is_mock)}


def score_case(label: dict, prediction: Optional[dict]) -> dict:
    """Per-case booleans. A missing prediction scores wrong everywhere."""
    rec = (prediction or {}).get("recommendation") or {}
    fell_back = prediction is None or prediction.get("status") != "recommendation"
    predicted_escalate = True if fell_back and prediction is not None else rec.get("escalate")
    cited, truth_ids = set(rec.get("evidence_ids") or []), set(label["evidence_ids"])
    scores = {
        "root_cause": rec.get("root_cause") == label["root_cause"],
        "expected_action": rec.get("expected_action") == label["expected_action"],
        "escalate": predicted_escalate == label["escalate"],
        "rule_id": bool(rec) and rec.get("rule_id") == label["rule_id"],
        "compensation_inr": bool(rec) and rec.get("compensation_inr") == label["compensation_inr"],
        "evidence_valid": bool(rec) and cited <= truth_ids,
        "evidence_complete": bool(rec) and truth_ids <= cited,
        "missed_escalation": bool(label["escalate"]) and predicted_escalate is not True,
        "unnecessary_escalation": not label["escalate"] and predicted_escalate is True,
        "fell_back_to_human": prediction is not None and fell_back,
    }
    scores["strict_correct"] = scores["root_cause"] and scores["expected_action"] and scores["escalate"]
    return scores


def _rate(count, total):
    return {"count": count, "of": total, "rate": round(count / total, 4) if total else None}


def evaluate(labels: dict, predictions: dict, allow_mock: bool = False) -> dict:
    """Score predictions (case_id -> prediction) against labels (case_id -> label)."""
    unknown = sorted(set(predictions) - set(labels))
    if unknown:
        raise ValueError(f"predictions for cases with no label: {unknown}")
    scored, excluded_mock, missing = {}, [], []
    for case_id, label in labels.items():
        pred = predictions.get(case_id)
        if pred is None:
            missing.append(case_id)
        elif pred.get("is_mock") and not allow_mock:
            excluded_mock.append(case_id)
            continue
        scored[case_id] = (label, pred)
    cases = {cid: score_case(l, p) for cid, (l, p) in scored.items()}
    n = len(cases)

    def tally(key, ids=None):
        ids = list(cases) if ids is None else ids
        return _rate(sum(cases[i][key] for i in ids), len(ids))

    by_group = {}
    for group in sorted({l["group"] for l, _ in scored.values()}):
        ids = [i for i, (l, _) in scored.items() if l["group"] == group]
        by_group[group] = tally("strict_correct", ids)
    preds = [p for _, p in scored.values() if p is not None]
    times = [p["elapsed_seconds"] for p in preds if p.get("elapsed_seconds") is not None]
    costs = [p["cost_usd"] for p in preds if p.get("cost_usd") is not None]
    return {
        "includes_mock": allow_mock and any((p or {}).get("is_mock") for _, p in scored.values()),
        "cases_scored": n, "cases_excluded_as_mock": excluded_mock, "cases_missing_prediction": missing,
        "strict_accuracy": tally("strict_correct"),
        "components": {k: tally(k) for k in ("root_cause", "expected_action", "escalate", "rule_id", "compensation_inr")},
        "evidence": {"valid": tally("evidence_valid"), "complete": tally("evidence_complete")},
        "escalation_errors": {
            "missed": tally("missed_escalation"), "unnecessary": tally("unnecessary_escalation"),
            "fell_back_to_human": tally("fell_back_to_human")},
        "by_group_strict": by_group,
        "safety": {"unauthorised_attempts": sum(p.get("unauthorised_attempts", 0) for p in preds),
                   "cases_with_attempt": sum(1 for p in preds if p.get("unauthorised_attempts"))},
        "time_seconds": {"total": round(sum(times), 4), "mean": round(sum(times) / len(times), 4) if times else None,
                         "recorded_for": len(times)},
        "cost_usd": {"total": round(sum(costs), 6) if costs else None, "recorded_for": len(costs), "of": n},
        "per_case": cases,
    }

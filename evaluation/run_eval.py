"""Run one architecture over a case set and write a results file (ADR 0005).

    python -m evaluation.run_eval --set dev --architecture baseline
    python -m evaluation.run_eval --set eval --architecture baseline --final

Mock mode is the default (MOCK_LLM=1): no API calls, and results are marked mock and left out of the
metrics unless --allow-mock is given (a plumbing check, never a result). The held-out set ("eval") is
for the final run only: it needs --final and each architecture may run on it once. That guard is a
safeguard against accidents, not a lock: deleting the results file removes it.
Labels are used only for scoring here; the architecture is given just the complaint and its metadata.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluation.metrics import evaluate, load_labels, prediction_from_result  # noqa: E402
from resolveupi.baseline import Baseline  # noqa: E402
from resolveupi.config import load_config  # noqa: E402
from resolveupi.agents.intake_model import make_intake_model  # noqa: E402
from resolveupi.llm import ClaudeLLM, LLMError, SarvamHTTP, get_llm  # noqa: E402
from resolveupi.mock_models import (ScriptedBaselineModel, ScriptedDecisionModel, ScriptedIntakeModel,  # noqa: E402
                                    ScriptedReplyModel)
from resolveupi.orchestrator import Pipeline  # noqa: E402
from resolveupi.pipeline import STAND_IN_NOTE, DecisionPipeline  # noqa: E402

CASE_SETS = {"dev": "complaints_dev.json", "eval": "complaints_eval.json"}
RESULTS_DIR = ROOT / "results"


def make_baseline(config):
    llm = ScriptedBaselineModel() if config.mock_llm else ClaudeLLM(config.api_key, config.model)
    if not config.mock_llm and not config.api_key:
        raise SystemExit("MOCK_LLM=0 but no ANTHROPIC_API_KEY is set (see .env.example)")
    return Baseline(llm)


def _decision_llm(config):
    """The model for the Decision Agent alone (same choice as make_multi_agent, so the two compare fairly)."""
    if config.provider == "sarvam":   # over plain HTTPS: needs no SDK install
        if not config.sarvam_api_key:
            raise SystemExit("LLM_PROVIDER=sarvam but no SARVAM_API_KEY is set (see .env.example)")
        return SarvamHTTP(config.sarvam_api_key, config.sarvam_model)
    try:
        return get_llm(config)
    except LLMError as exc:   # the same refusal PR 72's factory gave when no key is set
        raise SystemExit(str(exc))


def make_decision_pipeline(config):
    """The Decision Agent alone on a code stand-in Claim (kept from PR 72 so earlier runs stay comparable)."""
    if config.mock_llm:
        return DecisionPipeline(ScriptedDecisionModel())
    return DecisionPipeline(_decision_llm(config))


def make_multi_agent(config):
    """Intake, Decision and Communication agents plus the Evidence module and rule engine (ADR 0009)."""
    if config.mock_llm:
        return Pipeline(ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel())
    llm = _decision_llm(config)  # the same model for every agent (ADR 0003)
    return Pipeline(make_intake_model(llm), llm, llm)


# Each factory returns an object with run(complaint_text, metadata) -> result that has the
# BaselineResult attributes used below (status, recommendation, reasons, steps, tokens, ...).
ARCHITECTURES = {"baseline": make_baseline, "decision_pipeline": make_decision_pipeline, "multi_agent": make_multi_agent}
NOTES = {"decision_pipeline": STAND_IN_NOTE + " Not the full multi-agent design."}


def cost_usd(tokens, price_in, price_out):
    """Cost from token counts and prices given by the user (USD per million tokens); None if unknown."""
    if not tokens or price_in is None or price_out is None:
        return None
    return (tokens.get("input_tokens", 0) * price_in + tokens.get("output_tokens", 0) * price_out) / 1_000_000


def run_cases(system, complaints, price_in=None, price_out=None):
    """Give the system each complaint (text and metadata only) and collect predictions and audit records."""
    predictions, records = {}, {}
    for c in complaints:
        meta = {k: c[k] for k in ("complaint_id", "received_at", "language_hint")}
        result = system.run(c["text"], meta)
        case_id = c["complaint_id"].removeprefix("C-")
        predictions[case_id] = prediction_from_result(result, cost_usd(result.tokens, price_in, price_out))
        records[case_id] = {"status": result.status, "recommendation": result.recommendation,
                            "reasons": result.reasons, "tokens": result.tokens, "steps": result.steps,
                            "llm_calls": result.llm_calls, "tool_calls": result.tool_calls}
    return predictions, records


def final_results_exist(out_dir, architecture):
    return any(Path(out_dir).glob(f"final_eval_{architecture}_*.json"))


def run(case_set, architecture, config, out_dir=RESULTS_DIR, final=False, allow_mock=False,
        limit=None, price_in=None, price_out=None, data_root=ROOT):
    if case_set == "eval":
        if not final:
            raise SystemExit("the held-out set is for the final run only: add --final once development is frozen")
        if limit is not None:
            raise SystemExit("--limit cannot be used on the held-out set: run all 20 cases")
        if final_results_exist(out_dir, architecture):
            raise SystemExit(f"the held-out set was already run for {architecture}: it runs once, with no tuning afterwards")
    if case_set not in CASE_SETS:
        raise SystemExit(f"unknown case set {case_set!r}")
    complaints = json.loads((Path(data_root) / "data/cases" / CASE_SETS[case_set]).read_text(encoding="utf-8"))["complaints"]
    labels = load_labels(Path(data_root) / f"eval_truth/labels_{case_set}.json")
    if limit:
        complaints = complaints[:limit]
        labels = {k: labels[k] for k in [c["complaint_id"].removeprefix("C-") for c in complaints]}
    system = ARCHITECTURES[architecture](config)
    started = datetime.now().astimezone()
    predictions, records = run_cases(system, complaints, price_in, price_out)
    metrics = evaluate(labels, predictions, allow_mock=allow_mock)
    report = {
        "meta": {"architecture": architecture, "case_set": case_set, "final_run": bool(final),
                 "model": "scripted mock" if config.mock_llm else (config.sarvam_model if config.provider == "sarvam" else config.model) + " (all agents)", "mock_mode": config.mock_llm,
                 "allow_mock": allow_mock, "limited_to": limit, "started_at": started.isoformat(timespec="seconds"),
                 "prices_usd_per_million_tokens": {"input": price_in, "output": price_out},
                 "note": ("Mock run: predictions are excluded from the metrics unless allow_mock is set, and are never a result."
                          if config.mock_llm else "Live run.") + (" " + NOTES[architecture] if architecture in NOTES else "")},
        "metrics": metrics, "cases": records,
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y%m%d-%H%M%S")
    prefix = "final_eval" if case_set == "eval" else case_set
    path = out_dir / f"{prefix}_{architecture}_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path, report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", dest="case_set", choices=sorted(CASE_SETS), default="dev")
    ap.add_argument("--architecture", choices=sorted(ARCHITECTURES), default="baseline")
    ap.add_argument("--final", action="store_true", help="the one final run on the held-out set")
    ap.add_argument("--allow-mock", action="store_true", help="count mock predictions (plumbing check only)")
    ap.add_argument("--limit", type=int, help="run only the first N cases (development set only)")
    ap.add_argument("--price-in", type=float, help="USD per million input tokens (needed for cost)")
    ap.add_argument("--price-out", type=float, help="USD per million output tokens (needed for cost)")
    ap.add_argument("--out", default=str(RESULTS_DIR))
    a = ap.parse_args(argv)
    path, report = run(a.case_set, a.architecture, load_config(), a.out, a.final, a.allow_mock, a.limit,
                       a.price_in, a.price_out)
    m = report["metrics"]
    print(f"wrote {path}")
    print(f"cases scored: {m['cases_scored']}; excluded as mock: {len(m['cases_excluded_as_mock'])}; "
          f"strict accuracy: {m['strict_accuracy']['rate']}")


if __name__ == "__main__":
    main()

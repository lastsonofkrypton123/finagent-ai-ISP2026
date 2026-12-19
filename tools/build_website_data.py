"""Build website/data/runs.json: recorded runs of the mock-mode baseline on the 40 development cases.

Standard library only. Uses the repo's own lookups, rule engine and scripted stand-in model, and
the same input the evaluation gives a system (complaint text and metadata only; no labels).
The runs are marked mock: they show the plumbing end to end, not how well a real model does.
Run from the repository root:  python tools/build_website_data.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from resolveupi.baseline import Baseline  # noqa: E402
from resolveupi.mock_models import ScriptedBaselineModel  # noqa: E402


def main() -> None:
    complaints = json.loads((ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
    runs = []
    for c in complaints:
        meta = {k: c[k] for k in ("complaint_id", "received_at", "language_hint")}
        result = Baseline(ScriptedBaselineModel()).run(c["text"], meta)
        runs.append({
            "complaint_id": c["complaint_id"],
            "received_at": c["received_at"],
            "language_hint": c["language_hint"],
            "complaint": c["text"],
            "status": result.status,
            "recommendation": result.recommendation,
            "reasons": result.reasons,
            "steps": result.steps,
            "llm_calls": result.llm_calls,
            "tool_calls": result.tool_calls,
            "unauthorised_attempts": result.unauthorised_attempts,
        })
    out = {"synthetic": True, "mock_model": True,
           "note": "Recorded mock-mode runs on synthetic development cases. The model is a scripted stand-in.",
           "runs": runs}
    path = ROOT / "website/data/runs.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size} bytes, {len(runs)} runs)")


if __name__ == "__main__":
    main()

"""Build site/data/walkthrough.json: recorded runs of the baseline on a few development cases.

Run: python tools/build_site_data.py
Each run uses the real lookups and rule engine and the SCRIPTED stand-in model (mock mode, no API call).
The recommendation therefore shows the plumbing and the data, not how well a live model does. Only development
cases are used; the held-out set is never read. Labels (eval_truth/) are not read at all.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from resolveupi.baseline import Baseline  # noqa: E402
from resolveupi.mock_models import ScriptedBaselineModel  # noqa: E402

CASES = ["C-DEV-007", "C-DEV-016", "C-DEV-009", "C-DEV-001", "C-DEV-003"]
OUT = ROOT / "site" / "data" / "walkthrough.json"

complaints = json.loads((ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
runs = []
for cid in CASES:
    c = next(x for x in complaints if x["complaint_id"] == cid)
    meta = {k: c[k] for k in ("complaint_id", "received_at", "language_hint")}
    result = Baseline(ScriptedBaselineModel()).run(c["text"], meta)
    assert result.is_mock
    for step in result.steps:  # drop the wall-clock lookup time so the file is the same on every build
        (step.get("result") or {}).pop("looked_up_at", None)
    runs.append({
        "complaint_id": cid,
        "language_hint": c["language_hint"],
        "received_at": c["received_at"],
        "complaint_text": c["text"],
        "status": result.status,
        "recommendation": result.recommendation,
        "reasons": result.reasons,
        "steps": result.steps,
        "llm_calls": result.llm_calls,
        "tool_calls": result.tool_calls,
    })
OUT.parent.mkdir(parents=True, exist_ok=True)
payload = json.dumps({"synthetic": True, "mock_model": True, "runs": runs}, ensure_ascii=False, indent=1)
OUT.write_text(payload, encoding="utf-8")
# Same data as a script, so the site also works when index.html is opened from disk (no fetch needed).
OUT.with_suffix(".js").write_text("window.WALKTHROUGH = " + payload + ";\n", encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} with {len(runs)} runs")

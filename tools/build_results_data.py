"""Build website/data/results.json: a summary of the real (non-mock) evaluation runs in results/.

Standard library only. Run from the repository root:  python tools/build_results_data.py
Only summary numbers are written, no complaint text. Mock runs are left out. The held-out set is not summarised
here unless a final run file exists. Notes about each run come from tools/results_notes.json (written by hand:
what changed between runs and why a score may be optimistic).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    notes = json.loads((ROOT / "tools/results_notes.json").read_text(encoding="utf-8"))
    runs = []
    for path in sorted((ROOT / "results").glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        meta, m = report["meta"], report["metrics"]
        if meta.get("mock_mode") or meta.get("allow_mock") or m.get("includes_mock"):
            continue
        if m["cases_scored"] == 0 or "limited_to" in meta and meta["limited_to"]:
            continue
        runs.append({
            "file": path.name, "architecture": meta["architecture"], "case_set": meta["case_set"],
            "final_run": bool(meta["final_run"]), "model": notes.get("models", {}).get(path.name, meta["model"]), "started_at": meta["started_at"],
            "cases": m["cases_scored"], "strict": m["strict_accuracy"],
            "components": {k: v for k, v in m["components"].items()},
            "evidence": m["evidence"], "escalation_errors": m["escalation_errors"],
            "by_group_strict": m["by_group_strict"], "safety": m["safety"],
            "mean_seconds": m["time_seconds"]["mean"], "cost_usd": m["cost_usd"]["total"],
            "note": notes.get(path.name, ""),
        })
    out = {"synthetic": True, "runs": runs}
    target = ROOT / "website/data/results.json"
    target.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {target} ({len(runs)} real runs)")


if __name__ == "__main__":
    main()

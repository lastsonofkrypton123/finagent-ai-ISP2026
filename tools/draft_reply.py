"""Draft a customer reply for one development case, e.g.: python tools/draft_reply.py C-DEV-003

Needs MOCK_LLM=0 and LLM_PROVIDER=sarvam. The recommendation comes from the development answer key
(eval_truth/labels_dev.json) as a stand-in, because the Decision Agent is not built yet; it is not agent output.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from resolveupi.agents.communication import draft_reply  # noqa: E402
from resolveupi.llm import get_llm  # noqa: E402

complaint_id = sys.argv[1] if len(sys.argv) > 1 else "C-DEV-003"
complaints = json.loads((ROOT / "data/cases/complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
labels = json.loads((ROOT / "eval_truth/labels_dev.json").read_text(encoding="utf-8"))["labels"]
complaint = next(c for c in complaints if c["complaint_id"] == complaint_id)
label = next(l for l in labels if l["complaint_id"] == complaint_id)

llm = get_llm()
draft = draft_reply(llm, complaint["text"], complaint["language_hint"], label)
print(f"COMPLAINT ({complaint['language_hint']}): {complaint['text']}")
print(f"STAND-IN RECOMMENDATION (answer key, not agent output): {label['root_cause']} / {label['expected_action']}")
print(f"\nDRAFT REPLY ({draft.language}) - NOT SENT:\n{draft.text}")
for flag in draft.flags:
    print(f"CHECK: {flag}")
if draft.is_mock:
    print("(mock mode: set MOCK_LLM=0 and LLM_PROVIDER=sarvam for a real draft)")

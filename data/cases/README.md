# Complaints (agent-readable input)

`complaints_dev.json` (40) and `complaints_eval.json` (20, held out: run only after development is frozen).
Each complaint has `complaint_id`, `received_at`, `language_hint` (`en`, `hi` or `hinglish`) and `text`.
The transaction reference is in the text; the Intake agent must extract it. Synthetic data only.
Ground truth is in `eval_truth/`, never here. Regenerate everything with `python3 tools/generate_dataset.py`.

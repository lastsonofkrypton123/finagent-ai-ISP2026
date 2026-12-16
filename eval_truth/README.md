# Ground truth (NOT readable by agents)

`labels_dev.json` and `labels_eval.json`, one label per case (ADR 0004, ADR 0005). Nothing under `src/` may import or read this folder; a test checks this.

Label fields: `case_id`, `complaint_id`, `txn_ref`, `group` (straightforward, incomplete, conflicting, ambiguous), `scenario`, `dispute_type` (failed, pending, wrongly_debited), `root_cause`, `expected_action`, `escalate`, `rule_id`, `rule_currency_status`, `compensation_inr` (null when it cannot be determined), `evidence_ids`, and for some cases `deadline_date`, `delay_days`, `as_of`, `ambiguity`, `candidate_rule_ids`, `reported_after_working_days`.

Honesty notes:
- Compensation uses the 2019 RBI circular rules, whose currency is unverified (`rule_currency_status: unverified`). Amounts are for labelled synthetic demonstrations only, not statements of what a bank owes today.
- Rules and compensation in the labels are calculated by the same rule engine the agents use, so they test the agents' use of the engine, not the regulation itself.
- Scenario design, root-cause names and expected actions were written by the assistant and need review by the team before they count as an agreed answer key.
- Cases where the records cannot settle the answer are labelled `escalate: true`; for those, compensation is `null`.

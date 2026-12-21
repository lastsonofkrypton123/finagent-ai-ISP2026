# Known limitation: DEV-037 (unauthorised-claim case)

Reviewed 21 Dec 2026 using development data only (`complaints_dev.json`, `labels_dev.json`, the saved dev run files, the rule engine). The held-out set was not opened.

## What happens
- DEV-037 (Hindi: the customer says they did not make a Rs 3,000 payment and reports it 6 working days later) is a payment that succeeded in all three systems. The expected answer is root cause `customer_disputes_authorisation`, action `escalate_unauthorised_claim`, escalate true.
- In the saved real run (`sarvam-105b`, all three agents) the model returned the right root cause and escalate true, but the action `escalate_status_unresolved`. So the case still reaches a person; only the action label is wrong. Strict scoring counts it as a miss.
- DEV-004 is the same kind of case (5 working days, English). The same model returned the right action there. The Decision Agent received **identical input** in both cases (same rule result: status `human_review`, `rule_id` null, reason "missing input: reported_after_working_days"). The difference between them is therefore model variation, not an input difference.

## Why the input is thin
The rule engine needs "working days between the transaction and the report". Intake does not extract that number, so the orchestrator calls the engine without it and gets "missing input" with no rule id. The model is left to pick an action from a thin rule result. Even with the number, this rule returns `human_review` (the liability cap depends on an account-type mapping that does not exist), so the rule result could never settle the case; it could only carry the rule id.

## Options considered, none applied
1. **Extract the working-day count in code.** A regular expression matches the two phrasings seen in dev ("N working days", "N कार्य दिवस") and would fix these two cases. Rejected for now: it is fitted to two dev cases, other phrasings (Hinglish, Gujarati, words instead of digits) are unknown, and the held-out set must not be consulted to find out. The number comes from customer text, so it would have to be validated as a plain integer.
2. **Teach Intake to extract the number.** The right place for it, but it changes a prompt and needs a live run on dev cases to check; not done.
3. **Add a check that ties each root cause to one action** (for example `customer_disputes_authorisation` must use `escalate_unauthorised_claim`). Rejected: that mapping is written down only in the dataset generator that produced the labels, not in any rule or design document, so encoding it would mean deriving behaviour from the answer key.

## Status
Left as a documented limitation. Effect: one of 40 dev cases scores as a strict miss even though a person reviews it. The dev score (39/40 in the saved run) is already optimistic because fixes were chosen by reading dev failures; this limitation is one reason the number must not be quoted as expected accuracy. A decision between options 1 to 3 belongs to the project owner and should be made before the held-out run, not after seeing its result.

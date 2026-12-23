# Strict case-level accuracy as the primary metric, with per-component accuracy, safety and cost tracking, applied identically to both architectures

A case counts as correct only if its root cause, recommended action and escalation decision all match the labels, and we also report each component separately to show where a system fails. We track evidence grounding, rule and compensation accuracy, missed and unnecessary escalations, processing time, API cost and any attempted unauthorised action, using structured labels rather than exact wording. The 2019 RBI circular stays marked "currency unverified" until its applicability is confirmed, and no rule is presented as current until then.


## Note, 23 December 2026: the two architectures are not validated identically

The scoring above is the same for both. The code checks on a model's answer are not.

| Check before an answer counts as a recommendation | Multi-agent (`agents/decision.py`) | Single-agent baseline (`baseline.py`, unchanged) |
|---|---|---|
| Vocabulary, cited evidence, compensation and rule id from a rule result | yes | yes |
| Root cause must agree with the records | yes | no |
| Escalation forced by missing, conflicting or ambiguous evidence | yes | no (asked for in the prompt only) |
| Without escalation, only the action the root cause allows (23 December) | yes | no |
| Two possible rules, or pending past the deadline, forces escalation (23 December) | yes | no |
| Rejected answer | one retry, then a person | straight to a person |

So a difference between the two results is partly the effect of the code checks, not only of the architecture. Report it that way.

- The 23 December checks were written after seeing three wrong answers on **development** cases. They read only the Evidence and the
  rule results, never a label, but they are development-set tuning. Development scores from before and after are not comparable.
- Results recorded before 23 December (including those on the website) were produced without these checks.
- "Transfer or merchant payment" is detected from the payee address (`shopowner...`), a convention of the synthetic data
  (`tools/generate_dataset.py`). Real data would need a real merchant indicator.

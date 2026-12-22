# Decision Agent comparison: `main` (PR 72) versus the integration branch (`3e146af`)

**Status (22 Dec 2026): decided and done.** Option A (one unified Decision Agent on the integration interface with PR 72's checks ported) was chosen and is merged on `main` (PR 76). This file is kept as the record of the comparison. Original note: prepared 20 Dec 2026, read-only: no source file was changed. Nothing here is merged or decided; it is input for the integration choice.

Sources read: `origin/main` at `1362c50` (PR 72 plus the database PR 74) and commit `3e146af` ("Integrate website and build the three-agent pipeline", on `db/initial-schema` and `integrate/website-adoring-keller`).

## 1. What each one is

| | `main` (PR 72) | Integration branch (`3e146af`) |
|---|---|---|
| Entry point | `decide(llm, txn_ref, received_at, claimed_category, lookups, engine)` | `decide(llm, claim, evidence, rules, received_date)` |
| Who builds the facts | Inside the Decision Agent: `build_facts` calls the lookups' results, checks missing/amount/status conflicts, **picks the rule and runs the engine** (`_rule_for`) | Outside it: `evidence.py` (Evidence module) and `orchestrator.plan_rules` do this; Decision only receives `evidence` and `rules` |
| Input from Intake | A stand-in Claim from code (`pipeline.stand_in_claim`: reference by regex, category only if the text says "not me") | The real Intake Agent's Claim (amount, date phrase, category, summary, language) |
| Prompt content | Facts JSON; never sees complaint text or the Claim's summary | Claim view (including `summary_en`), Evidence view and rule results |
| Code checks after the model | Vocabulary; escalate flag matches action prefix; evidence ids subset; rule_id and compensation match the **single** calculated rule result; **root cause must agree with the records** (`_root_cause_problems`: reversal, status, delay); missing/conflict records force escalate with null compensation | Vocabulary; escalate flag; evidence ids; rule_id and compensation match **any** calculated result in a list; **escalation never lowered** when `must_escalate` finds a reason (missing, unavailable, conflict, unclear category, no calculated rule); missing/conflict force the matching `undetermined_*`/`conflicting_*` cause; **cause must be in `allowed_causes`** (derived from switch status, claim category, rules) |
| Retry | One retry with the rejection reasons, then human review | Same |
| Output tokens | 6000 | 8192 |
| Result object | `DecisionResult` with `facts`, `tokens`, `elapsed_seconds` | `DecisionResult` with `forced_escalation`, `llm_calls`; no facts/tokens (the orchestrator records them) |
| Tests | `tests/test_decision.py`, 19 tests, scripted model | Deleted in that branch; Decision is covered inside `tests/test_pipeline.py` and `test_intake_model_and_web.py` |

Shared: same `vocab.py` (identical, 32 lines), same `MAX_ATTEMPTS = 2`, same fallback (human review, nothing guessed), compensation accepted as 0 with null rule, model never calculates amounts, officer decides.

## 2. Real differences that matter

1. **Where the rule is chosen.** `main` does it inside Decision using only the three lookups (payee prefix for transfer versus merchant, reversal date, `as_of`). The branch does it in `plan_rules` (code outside the agent), including ambiguous payees (both categories shown, a person picks), pending over a day (no rule), and unauthorised claims (engine called with missing day count, which returns "missing input"). The two give the same answer on the simple cases and differ on: ambiguous shop-owner payee (`main`: no rule; branch: two results), unauthorised claims (`main`: only if status SUCCESS -> no rule; branch: calls the engine, rule needs review).
2. **Which checks are strict.** `main` binds the root cause to the records field by field (it rejects "reversed late" when the core record shows no reversal, and checks delay days against the rule). The branch binds it through `allowed_causes` (coarser: any of four failed-* causes are allowed for a FAILURE) but adds `must_escalate` (escalation cannot be lowered), which `main` only applies to missing/conflicting records. Neither has everything: `main` lacks the forced escalation for unclear category and no-calculated-rule; the branch lacks the reversal/delay consistency check.
3. **Prompt injection surface.** `main` never shows complaint-derived text to Decision. The branch shows the Claim's `summary_en`, which comes from the customer's text via Intake (still marked as data, but a larger surface).
4. **Claim fidelity.** `main`'s stand-in Claim ignores the customer's category except for "not me" markers; the branch uses the real Intake claim. This is why `main`'s evaluation "measures Decision given a simple Claim" and says so.
5. **Auditability.** `main` returns the exact facts shown to the model. The branch's orchestrator records Evidence, rules and steps for the audit trail (the same information, held by the caller).

## 3. Measured results already recorded (different conditions, not comparable)

- `main` (live `sarvam-105b`, `decision_pipeline`, stand-in Claim, 40 dev cases): run 2 27/40 (67.5%) before the root-cause check; **31/40 (77.5%)** after it; 1 fallback to human review; known misses DEV-004/037 (unauthorised called successful), DEV-006/031 (pending beyond deadline answered with compensation), DEV-011/021/035 (successful escalated as ambiguous). One run each; some change may be noise.
- Branch (live `sarvam-105b`, all three agents, real Intake, 40 dev cases): run 1 24/40; after fixes based on run 1's dev failures, run 2 **39/40 (97.5%)**, 0 fallbacks, mean 17.9 s per case; the miss is DEV-037.
- **Not comparable:** different Claim source (stand-in versus Intake), different fixes tuned on the same dev cases, one run each, held-out never run for either, the real baseline never run. The branch's 97.5% is optimistic (tuned on dev); the gap is not evidence that its Decision Agent alone is better, because Evidence/rules/Intake differ too.

## 4. The existing orchestration work (not on `main`)

Branch-only modules: `orchestrator.py` (Intake -> Evidence -> `plan_rules` -> Decision -> Communication, fixed order, every step recorded, reply is a draft, `sent: false`), `evidence.py` (deterministic, ADR 0009), `agents/intake_model.py` and `llm.py`/`config.py` provider changes (Sarvam, OpenAI-compatible), `ocr.py`, `web.py` (endpoints, sign-in check, inbox), and the tests `test_pipeline.py`, `test_intake_model_and_web.py`, `test_reply_languages.py`. `main` has instead `pipeline.py` (`DecisionPipeline`, stand-in Claim, no Communication) and `run_eval.py` architecture `decision_pipeline` (which the branch replaced with `multi_agent`).

## 5. Conflicts in a merge (files)

`src/resolveupi/agents/decision.py` (add/add, incompatible signatures), `src/resolveupi/mock_models.py` (scripted models differ), `evaluation/run_eval.py` (architecture registry). Additionally the branch **deletes** `pipeline.py` and `tests/test_decision.py` and part of `tests/test_run_eval.py` that PR 72 added. Taking either side silently drops the other's work.

## 6. Options (for you to choose; none applied)

- **A. Keep the branch's Decision signature, port `main`'s `_root_cause_problems` into it.** Gets forced escalation, allowed causes and the reversal/delay check. Port `main`'s 19 tests (adapted to the new signature) so PR 72's coverage is not lost. Keep `main`'s `pipeline.py`/`decision_pipeline` as a second evaluation architecture only if the stand-in comparison is still wanted.
- **B. Keep `main`'s Decision (facts built inside) and make the orchestrator call it.** Smallest change to merged code and tests; lose `must_escalate`/`allowed_causes` unless ported; rule selection would need the ambiguous-payee and unauthorised cases added to `_rule_for` or the orchestrator would keep `plan_rules` and pass its results in.
- **C. Run both as named architectures** (`decision_pipeline` and `multi_agent`) in `run_eval.py`, which is the honest way to compare them on the held-out set once, at the end.

Risk to watch in any option: results tuned on the 40 dev cases (both sides did this), and the recorded leakage concern about the held-out labels (LOG.md, 20 Dec) must be disclosed with any held-out result.

## 7. Not verified

Behavioural equivalence of the two on the 40 dev cases was not measured here (would need running both with the same scripted model; not done to avoid touching either implementation). Line counts and signatures were read from git objects; the recorded accuracy figures are quoted from each branch's LOG, not re-run.

# LLM fallback and Decision checks: what was verified (23 December 2026)

Branch `feature/llm-fallback`. Synthetic **development** cases only; held-out cases not opened. No database, preview or deployment.
Bank records came from the development-only bank API running on the developer's computer.

## Where the strengthened rules come from
They read the Evidence (the three records) and the rule engine's results. Nothing in `src/` reads an answer label.

| Rule | Input |
|---|---|
| Two candidate rules (transfer or merchant) forces escalation | `plan_rules` output, chosen from the payee address |
| Pending with no rule result forces escalation | switch status, transaction date (`plan_rules` gives none after one day) |
| Without escalation, only one action per root cause | the root cause, already checked against the records |

`tests/test_decision_from_evidence.py` builds invented records (no dataset reference, no label), offers every possible answer
and checks that ambiguous cases accept only escalations without money, and that a reversal is only ever accepted for a failed,
unreversed payment. The same tests fail against `main`'s checks.

Limits: the rules were written **after** seeing three wrong answers on development cases, so they are development-set tuning.
The merchant/transfer ambiguity is detected from a `shopowner` payee address, a convention of the synthetic data.

## Live Sarvam (`sarvam-105b`), fallback off
13 development cases, one at a time: the three affected, the other transfer/merchant and pending-beyond cases, and one of each
other scenario. 46 calls, all HTTP 200, about 47k input and 138k output tokens.

- Root cause, action and escalation matched the answer key on 13 of 13. C-DEV-009 returned no compensation where the key says 0.
- 7 of 13 needed the one Decision retry. Every rejected first answer was also rejected by `main`'s checks.
- The new checks changed the verdict on **none** of the 20 Decision replies.
- Time per case 22 to 44 s of the 55 s budget, without sign-in or database save. That margin is thin: a slower case would lose
  its second Decision attempt or its reply draft (it goes to a person, nothing is guessed).
- One run of 13 cases is not an accuracy figure and is not comparable with earlier 40-case runs.

## Live Gemini (`gemini-3.5-flash-lite`), Sarvam simulated as failing
- Before the new checks, 12 cases: 10 recommendations, 2 to a person. Three recommendations were wrong and accepted
  (C-DEV-006, 007, 019).
- After them, re-run of those three: 006 and 007 matched. **019 still names the wrong root cause** (`failed_and_not_reversed`
  instead of `failed_and_not_reversed_category_ambiguous`); action and escalation were right and no amount was given.
  An officer would see a misleading cause on a correctly escalated case.
- The other Gemini cases were not re-run after the checks; their recorded answers still pass them.

### Availability
Free tier, a few dozen calls in one day. Seen: HTTP 503 at Intake (C-DEV-004), at Decision (C-DEV-010) and at a reply draft
(C-DEV-006 re-run); one reply draft cut at the 15 s limit (C-DEV-019); one Intake failure on a C-DEV-019 re-run that succeeded
a minute later. Each ended with a person or an empty draft. Do not present Gemini as a reliable backup on this evidence.
C-DEV-004's message said Intake "failed its checks twice" although the second attempt was a 503.

## Evaluation
The baseline is unchanged and is validated less strictly. See the note in ADR 0005.

## Not verified
A real Sarvam failure (only simulated), the signed-in page, saving and audit rows in a database, a Vercel preview, time limits
under load.

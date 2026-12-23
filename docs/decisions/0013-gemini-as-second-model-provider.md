# Gemini as a second model provider behind Sarvam

**Status:** built on `feature/llm-fallback` (23 December 2026), awaiting review. Off by default; production ignores it.

The TA asked for an automatic fallback provider. Sarvam (`sarvam-105b`) stays primary; Gemini (`gemini-3.5-flash-lite`) gets at
most one try when Sarvam fails as a provider: timeout, no connection, 408/5xx, 429, 401-403 or an unreadable reply. Other 4xx,
used-up tokens, blocked content and answers rejected by an agent's checks do not fall back. Both providers get the same prompts
and pass the same checks. A provider that failed is skipped for the rest of the case; after a 429 it is left alone until
`Retry-After` (per server instance).

Each web request has a 55 s budget (the function limit is 60 s). Model calls leave 10 s for checks, saving and audit; Intake
also leaves room for the bank lookups, Decision and the reply. With a second provider Sarvam gets at most 20 s and Gemini 15 s.
The budget applies with the fallback off too, so one Sarvam call is no longer capped at a flat 60 s. The numbers are estimates,
not tuned on measurements. Database statements and the sign-in checks are not hard-bounded by the budget.

Gemini is on its free tier for controlled synthetic testing only: Google may use that text for training and reviewers may read
it. The server therefore sends Gemini nothing unless the complaint matches a development case
(`data/cases/complaints_dev.json`) character for character; typed, edited or different image text stays with Sarvam.
Production (`VERCEL_ENV=production`) never uses the second provider; removing that guard needs a new decision.

Evaluation, the baseline and OCR do not use the fallback. Provider, model, agent, status, latency and fallback reason appear in
API Activity and, through the existing `audit_log.details`, in the audit trail. No database migration.

Results and limits: `docs/engineering/llm-fallback-verification.md`. The Decision checks were tightened on the same branch (ADR 0005 note).

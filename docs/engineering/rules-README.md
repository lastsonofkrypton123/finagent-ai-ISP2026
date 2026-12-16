# rules.json

Rules for the rule engine (ADR 0006, issue 4). Every rule has: `id`, `category`, `deadline`, `amount`,
`source` (name, URL, tier), `publication_date`, `currency_status`, `last_verified_date`.
Extra fields: `title`, `effective_date`, `effective_until`, `currency_note`, `verification_method`,
`usage`, `research_ids` (links to `research/`).

`usage` tells the engine what it may do:
- `labelled_demo_only`: may be applied to synthetic cases, always labelled as currency unverified
- `needs_human_review`: the engine must flag it for an officer (superseded soon, or inputs missing)
- `blocked`: not in force or not reliable; never applied

Honesty rules: no rule is marked current (none has been confirmed). A null or "not recorded" value means
the research did not capture it; it is never guessed. NPCI circulars are not included: they were not read.
Pricing and competitor claims do not belong here.

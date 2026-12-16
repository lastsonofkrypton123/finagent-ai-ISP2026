# Retro: Intake Agent session (15 December 2026)

**This retro was done by hand, not by the `retro` skill.** That skill sits in the plugin's `in-progress` folder, which the plugin README says is excluded from the plugin, and it is described there as a stub ("design notes only, not functional yet"). The steps below follow its own `SKILL.md`: read the session, look for improvements to the coding agent's environment in each category, present them by severity. The only primary source was this session's own record plus a quick look at the repository's checks; older session logs were not searched. Nothing below has been applied yet.

## Candidates, most severe first

### 1. A commit hook contradicts `CLAUDE.md` (steering conflict)
A stop hook asked for a commit and push repeatedly during the session. `CLAUDE.md` says "Do not commit or push unless the user asks". Each time the agent had to explain and re-ask, which cost the user turns.
- **Fix:** make them agree. Either change the hook so it only fires when the user has opted in, or note in `CLAUDE.md` that the hook does not override the rule. This is the user's decision, because the hook is their setup.

### 2. No single check command and no guardrail (automated checks)
The repository has no CI, no pre-commit hook and no documented way to run the tests. Tests and mypy were run by hand, and mypy only at the end, when it reported 5 type errors that had been there all along.
- **Fix:** add one `check` script that compiles, runs mypy and runs the tests, then a CI job that runs it. mypy is not in the standard library, so it needs the user's approval as a development tool (`CLAUDE.md`: install nothing without asking).
- **Also:** turn the plan's rule "never import `eval_truth/` from `src/`" into a real test once that folder exists, and automate the manual secrets scan from the Session 3 log, since the repository is public.

### 3. Model-boundary rules were only in the agent's head (coding standards)
The code review found four real bugs of one family, all trusting model output too much: a blank quote passed, a date was not checked against its quote, malformed types crashed, and a model error escaped. A reviewer with no written rule could miss the same family again.
- **Fix:** add a short `CODING_STANDARDS.md` with three judgement rules for every agent: model output is untrusted; every value the model claims is checked against its source; a model or API failure is a failed attempt, never a crash.

### 4. A wrong git command discarded uncommitted work (agent mistake)
To prove a test was meaningful, a temporary change was made and then undone with `git checkout <file>`, which also discarded an uncommitted real fix. It was noticed at once and reapplied; nothing was lost.
- **Fix:** commit the green state before any mutation check. A habit for the agent, not a repository change.

### 5. Navigation: the named design file did not exist, and `CLAUDE.md` is stale
The request named `docs/design.md`, which does not exist. The design lives in `docs/adr/` and `IMPLEMENTATION_PLAN.md`, and nothing pointed there. The `CLAUDE.md` read-first list does not mention them or `CONTEXT.md`.
- **Stale in `CLAUDE.md`:** the repository structure section omits `docs/`, `src/` and `tests/`. It names the repository `finagent-ai`, but the session ran in `finagent-ai-ISP2026`; `PROJECT_CONTEXT.md` calls a folder with that name "an earlier personal repo ... not the team repo". Which is right is **unresolved** and the team should settle it.
- **Fix:** add one pointer line (design in `docs/adr/` and `IMPLEMENTATION_PLAN.md`, vocabulary in `CONTEXT.md`) and delete the structure list, since the directory already shows it.

### 6. Information access: the tracker setup was never run
`to-spec` and `to-tickets` expect a configured issue tracker and label vocabulary. None was provided, so GitHub Issues and the `ready-for-agent` label were improvised.
- **Fix:** run `/setup-matt-pocock-skills` once. It records the tracker, labels and docs layout.
- **Also:** real-model runs need API credits, so whether the model follows the Intake prompt could not be tested. This is the existing blocker B1.

### 7. Duplicated decisions across files (sediment)
The same decisions appear in the ADRs, `LOG.md`, `SESSION_HANDOVER.md` and `PROJECT_CONTEXT.md`. The Session 3 log entry restates ADR text at length. `IMPLEMENTATION_PLAN.md`'s ADR table stops at 0007 and is missing ADR 0008.
- **Fix:** keep decisions only in the ADRs; make the handover and log point to them; add ADR 0008 to the plan's table.

### 8. Small tool slips (tool economy)
Two edit calls used the wrong parameter names, and a file write and the test that depended on it were issued in the same step; it worked by luck of ordering. Dependent steps should run in sequence.

## What worked and should stay
- The honesty rules in `CLAUDE.md` kept claims honest, including the documented limits in the pull request.
- Agreeing one test seam early kept the tests small and stable.
- The prototype found three design gaps before any code existed.
- Writing each test first meant every fix was tested before it was applied.

## Status of these candidates
None applied as of this file's creation. Items 1, 2 and 6 need the user's decision (their hook, an installed tool, their setup). Items 5 and 7 are safe edits to project files; item 3 is a new file.

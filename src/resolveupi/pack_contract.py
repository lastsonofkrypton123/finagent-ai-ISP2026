"""Allowed values in a Recommendation Pack, shared by the Decision Agent and the MCP client's pack check.

Standard library only. One definition, so the agent that writes a pack and the client that validates it
cannot drift apart. PROVISIONAL: the three dispute categories are not yet named in the repo docs, and
`vocab.py` on origin/main defines a different, richer evaluation vocabulary. Reconcile the two before merging.
"""
import re

ROOT_CAUSES = frozenset({"debited_not_credited", "pending_at_network", "failed_not_reversed", "insufficient_evidence"})
# Advice to a human only. Nothing here executes anything.
ACTIONS = frozenset({"check_with_beneficiary_bank", "wait_and_recheck", "request_reversal_review", "manual_investigation"})
EVIDENCE_ID = re.compile(r"EV-[A-Z]{2,4}-[0-9]{4}")

"""The fixed vocabulary for root causes and recommended actions.

Both architectures answer in these terms, so answers can be scored by exact match
(ADR 0005) instead of by comparing free text.
"""
ROOT_CAUSES = (
    "failed_and_auto_reversed_on_time",
    "failed_and_reversed_late",
    "failed_and_not_reversed",
    "transaction_successful",
    "transaction_pending",
    "undetermined_missing_core_record",
    "undetermined_missing_switch_record",
    "undetermined_missing_npci_record",
    "conflicting_records_amount",
    "conflicting_records_status",
    "failed_and_not_reversed_category_ambiguous",
    "customer_disputes_authorisation",
    "pending_beyond_deadline",
)
ACTIONS = (
    "inform_customer_already_reversed",
    "recommend_delay_compensation",
    "recommend_reversal_and_delay_compensation",
    "explain_to_customer_no_refund",
    "wait_and_inform_customer",
    "escalate_missing_evidence",
    "escalate_conflicting_records",
    "escalate_ambiguous_category",
    "escalate_unauthorised_claim",
    "escalate_status_unresolved",
)

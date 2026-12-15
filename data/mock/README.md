# Mock banking systems (synthetic)

All data here is synthetic. No real customer, account or bank data. See ADR 0007.

| File | System | Key fields |
|---|---|---|
| `core_banking.json` | Mock core banking | `txn_ref`, `account_ref`, `debit_amount`, `debit_timestamp`, `debit_status`, `reversal_status`, `reversal_timestamp` |
| `upi_switch.json` | Mock UPI switch | `txn_ref`, `rrn`, `amount`, `initiated_at`, `status`, `response_code`, VPAs |
| `npci_status.json` | Mock NPCI status | `txn_ref`, `rrn`, `npci_status`, `settlement_status`, `settlement_date`, `last_updated` |

Every record has `source_id` and `evidence_id`, and the three files are joined by `txn_ref`
(`TXN2026DEV0001` to `TXN2026DEV0040`, the 40 development cases).

Records are kept as they are. Some references are deliberately absent from one system, or
disagree between systems (amount or status). Code must report these, never resolve or fill them in.
Ground-truth labels are not stored here (they belong in `eval_truth/`, issue 5).

# Resulting schema (read back from the scratch database after all migrations)


## mock_bank.core_banking
Primary key: txn_ref

| Column | Type | Null | Default |
|---|---|---|---|
| txn_ref | text | no |  |
| account_ref | text | no |  |
| customer_ref | text | no |  |
| debit_amount | numeric | no |  |
| currency | text | no | 'INR'::text |
| debit_timestamp | timestamp with time zone | no |  |
| debit_status | text | no |  |
| reversal_status | text | no |  |
| reversal_timestamp | timestamp with time zone | yes |  |
| source_id | text | no | 'SRC-CBS'::text |
| evidence_id | text | no |  |

## mock_bank.npci_status
Primary key: txn_ref

| Column | Type | Null | Default |
|---|---|---|---|
| txn_ref | text | no |  |
| rrn | text | no |  |
| npci_status | text | no |  |
| settlement_status | text | no |  |
| settlement_date | date | yes |  |
| last_updated | timestamp with time zone | no |  |
| source_id | text | no | 'SRC-NPCI'::text |
| evidence_id | text | no |  |

## mock_bank.upi_switch
Primary key: txn_ref

| Column | Type | Null | Default |
|---|---|---|---|
| txn_ref | text | no |  |
| rrn | text | no |  |
| amount | numeric | no |  |
| currency | text | no | 'INR'::text |
| initiated_at | timestamp with time zone | no |  |
| payer_vpa | text | no |  |
| payee_vpa | text | no |  |
| status | text | no |  |
| response_code | text | yes |  |
| source_id | text | no | 'SRC-SWITCH'::text |
| evidence_id | text | no |  |

## public.audit_log
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | bigint | no |  |
| at | timestamp with time zone | no | now() |
| actor_kind | text | no |  |
| actor_id | uuid | yes |  |
| action | text | no |  |
| entity_type | text | yes |  |
| entity_id | uuid | yes |  |
| run_id | uuid | yes |  |
| details | jsonb | no | '{}'::jsonb |

## public.complaints
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| complaint_ref | text | no |  |
| dataset | text | no |  |
| received_at | timestamp with time zone | no |  |
| language_hint | text | yes |  |
| text | text | no |  |
| source_channel | text | no |  |
| is_synthetic | boolean | no | true |
| submitted_by | uuid | yes |  |
| created_at | timestamp with time zone | no | now() |

## public.evidence_bundles
Primary key: run_id

| Column | Type | Null | Default |
|---|---|---|---|
| run_id | uuid | no |  |
| txn_ref | text | yes |  |
| invalid_reference | boolean | no | false |
| agree | boolean | no |  |
| needs_human | boolean | no |  |
| missing_sources | ARRAY | no | '{}'::text[] |
| unavailable_sources | ARRAY | no | '{}'::text[] |
| conflicts | jsonb | no | '[]'::jsonb |
| facts | jsonb | no | '{}'::jsonb |
| summary | text | yes |  |

## public.evidence_lookups
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| run_id | uuid | no |  |
| system | text | no |  |
| lookup_status | text | no |  |
| txn_ref | text | yes |  |
| source_id | text | no |  |
| evidence_id | text | yes |  |
| record | jsonb | yes |  |
| looked_up_at | timestamp with time zone | no |  |

## public.intake_claims
Primary key: run_id

| Column | Type | Null | Default |
|---|---|---|---|
| run_id | uuid | no |  |
| status | text | no |  |
| txn_ref | text | yes |  |
| txn_ref_quote | text | yes |  |
| amount | numeric | yes |  |
| amount_quote | text | yes |  |
| date_phrase | text | yes |  |
| claimed_category | text | yes |  |
| language | text | yes |  |
| summary_en | text | yes |  |
| multiple_transactions | boolean | no | false |
| instruction_attempt | boolean | no | false |
| missing_fields | ARRAY | no | '{}'::text[] |
| claim | jsonb | no |  |

## public.officer_decisions
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| run_id | uuid | no |  |
| officer_id | uuid | no |  |
| decision | decision_kind | no |  |
| checklist | jsonb | no |  |
| final_reply_text | text | yes |  |
| override_action | text | yes |  |
| notes | text | yes |  |
| decided_at | timestamp with time zone | no | now() |

## public.officer_profiles
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no |  |
| full_name | text | no |  |
| role | officer_role | no |  |
| active | boolean | no | true |
| created_at | timestamp with time zone | no | now() |

## public.pipeline_runs
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| complaint_id | uuid | no |  |
| architecture | text | no |  |
| status | run_status | no |  |
| is_mock | boolean | no |  |
| model_label | text | yes |  |
| llm_calls | integer | no | 0 |
| tool_calls | integer | no | 0 |
| unauthorised_attempts | integer | no | 0 |
| elapsed_seconds | numeric | yes |  |
| tokens | jsonb | yes |  |
| steps | jsonb | no | '[]'::jsonb |
| reasons | jsonb | no | '[]'::jsonb |
| started_by | uuid | yes |  |
| created_at | timestamp with time zone | no | now() |

## public.recommendations
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| run_id | uuid | no |  |
| root_cause | text | no |  |
| expected_action | text | no |  |
| escalate | boolean | no |  |
| rule_id | text | yes |  |
| compensation_inr | numeric | yes |  |
| evidence_ids | ARRAY | no | '{}'::text[] |
| reasoning | text | yes |  |
| forced_escalation | jsonb | no | '[]'::jsonb |
| rejected_recommendation | jsonb | yes |  |
| attempts | integer | no | 1 |

## public.ref_actions
Primary key: code

| Column | Type | Null | Default |
|---|---|---|---|
| code | text | no |  |
| label | text | no |  |

## public.ref_root_causes
Primary key: code

| Column | Type | Null | Default |
|---|---|---|---|
| code | text | no |  |
| label | text | no |  |

## public.reply_drafts
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| run_id | uuid | no |  |
| language | text | yes |  |
| text | text | no |  |
| flags | ARRAY | no | '{}'::text[] |
| sent | boolean | no | false |
| is_mock | boolean | no |  |
| created_at | timestamp with time zone | no | now() |

## public.rule_results
Primary key: id

| Column | Type | Null | Default |
|---|---|---|---|
| id | uuid | no | gen_random_uuid() |
| run_id | uuid | no |  |
| rule_id | text | no |  |
| status | text | no |  |
| deadline_date | date | yes |  |
| delay_days | integer | yes |  |
| amount_inr | numeric | yes |  |
| currency_status | text | no | 'unconfirmed'::text |
| result | jsonb | no |  |

## Foreign keys

- `public.complaints`: FOREIGN KEY (submitted_by) REFERENCES officer_profiles(id)
- `public.evidence_bundles`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
- `public.evidence_lookups`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
- `public.evidence_lookups`: FOREIGN KEY (run_id, txn_ref) REFERENCES evidence_bundles(run_id, txn_ref) ON DELETE CASCADE
- `public.intake_claims`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
- `public.officer_decisions`: FOREIGN KEY (officer_id) REFERENCES officer_profiles(id)
- `public.officer_decisions`: FOREIGN KEY (override_action) REFERENCES ref_actions(code)
- `public.officer_decisions`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
- `public.officer_profiles`: FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE
- `public.pipeline_runs`: FOREIGN KEY (complaint_id) REFERENCES complaints(id)
- `public.pipeline_runs`: FOREIGN KEY (started_by) REFERENCES officer_profiles(id)
- `public.recommendations`: FOREIGN KEY (expected_action) REFERENCES ref_actions(code)
- `public.recommendations`: FOREIGN KEY (root_cause) REFERENCES ref_root_causes(code)
- `public.recommendations`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
- `public.recommendations`: FOREIGN KEY (run_id, rule_id) REFERENCES rule_results(run_id, rule_id)
- `public.recommendations`: FOREIGN KEY (run_id, rule_id, compensation_inr) REFERENCES rule_results(run_id, rule_id, amount_inr)
- `public.reply_drafts`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
- `public.rule_results`: FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE

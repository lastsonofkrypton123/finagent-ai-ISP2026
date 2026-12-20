# Migration validation report

Database: PostgreSQL 17.12 (scratch server, Supabase lookalike shim; the real Supabase project was not touched).

Checks run: 129. Passed: 129. Failed: 0.

| Group | Check | Expected | Got | Result |
|---|---|---|---|---|
| migrations | 20261220150001_types_and_reference.sql applies | `ok` | `ok` | pass |
| migrations | 20261220150002_officer_profiles.sql applies | `ok` | `ok` | pass |
| migrations | 20261220150003_mock_bank.sql applies | `ok` | `ok` | pass |
| migrations | 20261220150004_cases_and_agent_outputs.sql applies | `ok` | `ok` | pass |
| migrations | 20261220150005_decisions_and_audit.sql applies | `ok` | `ok` | pass |
| migrations | 20261220150006_rls_and_grants.sql applies | `ok` | `ok` | pass |
| structure | 16 application tables exist | `16` | `16` | pass |
| structure | no eval_truth schema in the application database | `0` | `0` | pass |
| structure | RLS enabled and forced on every non-reference public table | `[]` | `[]` | pass |
| structure | foreign keys present (count) | `True` | `True` | pass |
| structure | root causes / actions seeded | `(13, 10)` | `(13, 10)` | pass |
| structure | ref tables equal vocab.py | `True` | `True` | pass |
| structure | anon has no privilege on mock_bank | `0` | `0` | pass |
| structure | authenticated has no privilege on mock_bank | `0` | `0` | pass |
| structure | public has no privilege on mock_bank | `0` | `0` | pass |
| hardening | no function lives in the exposed schema public | `[]` | `[]` | pass |
| hardening | every security-definer function has an empty search_path | `[]` | `[]` | pass |
| hardening | anon cannot execute any trigger function | `[]` | `[]` | pass |
| hardening | authenticated cannot execute any trigger function | `[]` | `[]` | pass |
| hardening | anon cannot execute the role helpers | `False` | `False` | pass |
| hardening | anon has no usage on schema private | `False` | `False` | pass |
| hardening | authenticated has no privilege on any sequence | `0` | `0` | pass |
| hardening | no table in public or mock_bank is readable by anon | `[]` | `[]` | pass |
| loader | first load counts | `{'complaints': 40, 'core_banking': 38, 'upi_switch': 38, 'npci_status': 37}` | `{'complaints': 40, 'core_banking': 38, 'upi_switch': 38, 'npci_status': 37}` | pass |
| loader | second load changes nothing (repeatable) | `{'complaints': 40, 'core_banking': 38, 'upi_switch': 38, 'npci_status': 37}` | `{'complaints': 40, 'core_banking': 38, 'upi_switch': 38, 'npci_status': 37}` | pass |
| loader | no held-out mock record in mock_bank | `0` | `0` | pass |
| loader | no held-out complaint in the database | `0` | `0` | pass |
| loader | held-out records skipped | `{'core_banking': 19, 'upi_switch': 19, 'npci_status': 19}` | `{'core_banking': 19, 'upi_switch': 19, 'npci_status': 19}` | pass |
| loader | loader code never opens held-out or label files | `[]` | `[]` | pass |
| anon | anon: read complaints | `denied` | `denied` | pass |
| anon | anon: read officer_profiles | `denied` | `denied` | pass |
| anon | anon: read pipeline_runs | `denied` | `denied` | pass |
| anon | anon: read recommendations | `denied` | `denied` | pass |
| anon | anon: read audit_log | `denied` | `denied` | pass |
| anon | anon: read officer_decisions | `denied` | `denied` | pass |
| anon | anon: read mock_bank.core_banking | `denied` | `denied` | pass |
| no profile | pending: sees no complaints | `rows=0` | `rows=0` | pass |
| no profile | pending: sees no officer profile | `rows=0` | `rows=0` | pass |
| no profile | pending: cannot grant self admin | `denied` | `denied` | pass |
| no profile | pending: cannot record a decision | `denied` | `denied` | pass |
| inactive | inactive officer: sees no complaints | `rows=0` | `rows=0` | pass |
| inactive | inactive officer: cannot record a decision | `denied` | `denied` | pass |
| officer | officer: reads the 40 dev complaints | `rows=40` | `rows=40` | pass |
| officer | officer: reads agent outputs | `rows=1` | `rows=1` | pass |
| officer | officer: reads only own profile | `rows=1` | `rows=1` | pass |
| officer | officer: cannot read the audit log | `rows=0` | `rows=0` | pass |
| officer | officer: cannot read mock_bank | `denied` | `denied` | pass |
| officer | officer: records own approval | `ok` | `ok` | pass |
| officer | officer: cannot record a decision as someone else | `denied` | `denied` | pass |
| officer | officer: cannot override (senior only) | `denied` | `denied` | pass |
| officer | officer: cannot make self admin | `blocked` | `blocked` | pass |
| officer | officer: cannot add a profile | `denied` | `denied` | pass |
| officer | officer: cannot create a complaint | `denied` | `denied` | pass |
| officer | officer: cannot create a run | `denied` | `denied` | pass |
| officer | officer: cannot edit a recommendation | `denied` | `denied` | pass |
| officer | officer: cannot write the audit log | `denied` | `denied` | pass |
| senior | senior officer: can override | `ok` | `ok` | pass |
| auditor | auditor: reads the audit log | `rows=6` | `rows=6` | pass |
| auditor | auditor: reads complaints | `rows=40` | `rows=40` | pass |
| auditor | auditor: cannot record a decision | `denied` | `denied` | pass |
| admin | admin: adds an officer profile | `ok` | `ok` | pass |
| admin | admin: reads all profiles | `rows=5` | `rows=5` | pass |
| admin | admin: reads the audit log | `rows=6` | `rows=6` | pass |
| admin | admin: cannot create agent outputs | `denied` | `denied` | pass |
| agent role | agent: reads mock_bank | `rows=38` | `rows=38` | pass |
| agent role | agent: cannot change mock_bank | `denied` | `denied` | pass |
| agent role | agent: cannot delete from mock_bank | `denied` | `denied` | pass |
| agent role | agent: inserts a web complaint | `ok` | `ok` | pass |
| agent role | agent: inserts a run | `ok` | `ok` | pass |
| agent role | agent: cannot edit a recommendation | `denied` | `denied` | pass |
| agent role | agent: cannot delete a complaint | `denied` | `denied` | pass |
| agent role | agent: cannot read profiles | `denied` | `denied` | pass |
| agent role | agent: cannot read the audit log | `denied` | `denied` | pass |
| agent role | agent: appends to the audit log | `ok` | `ok` | pass |
| agent role | agent: cannot record an officer decision | `denied` | `denied` | pass |
| constraints | held-out complaint refused (dataset 'eval') [complaints_dataset_check] | `complaints_dataset_check` | `complaints_dataset_check` | pass |
| constraints | non-synthetic complaint refused [complaints_is_synthetic_check] | `complaints_is_synthetic_check` | `complaints_is_synthetic_check` | pass |
| constraints | complaint over 2000 characters refused [complaints_text_check] | `complaints_text_check` | `complaints_text_check` | pass |
| constraints | a reply marked sent is refused [reply_drafts_sent_check] | `reply_drafts_sent_check` | `reply_drafts_sent_check` | pass |
| constraints | compensation without a rule is refused [recommendations_compensation_needs_rule] | `recommendations_compensation_needs_rule` | `recommendations_compensation_needs_rule` | pass |
| constraints | unknown root cause refused (foreign key) [recommendations_root_cause_fkey] | `recommendations_root_cause_fkey` | `recommendations_root_cause_fkey` | pass |
| constraints | unknown action refused (foreign key) [recommendations_expected_action_fkey] | `recommendations_expected_action_fkey` | `recommendations_expected_action_fkey` | pass |
| constraints | run without a complaint refused (foreign key) [pipeline_runs_complaint_id_fkey] | `pipeline_runs_complaint_id_fkey` | `pipeline_runs_complaint_id_fkey` | pass |
| constraints | override without an action refused [officer_decisions_check] | `officer_decisions_check` | `officer_decisions_check` | pass |
| constraints | badly formed mock reference refused [core_banking_txn_ref_check] | `core_banking_txn_ref_check` | `core_banking_txn_ref_check` | pass |
| constraints | duplicate evidence id refused [core_banking_evidence_id_key] | `core_banking_evidence_id_key` | `core_banking_evidence_id_key` | pass |
| constraints | a second recommendation for one run refused [recommendations_run_id_key] | `recommendations_run_id_key` | `recommendations_run_id_key` | pass |
| constraints | a fourth lookup system refused [evidence_lookups_system_check] | `evidence_lookups_system_check` | `evidence_lookups_system_check` | pass |
| integrity | compensation equal to the rule result is accepted | `ok` | `ok` | pass |
| integrity | compensation different from the rule result is refused [recommendations_compensation_matches_rule_fkey] | `recommendations_compensation_matches_rule_fkey` | `recommendations_compensation_matches_rule_fkey` | pass |
| integrity | compensation from a rule that was not calculated is refused [recommendations_compensation_matches_rule_fkey] | `recommendations_compensation_matches_rule_fkey` | `recommendations_compensation_matches_rule_fkey` | pass |
| integrity | a rule that is not among the run's results is refused [recommendations_rule_in_run_fkey] | `recommendations_rule_in_run_fkey` | `recommendations_rule_in_run_fkey` | pass |
| integrity | another run's rule result cannot back the compensation [recommendations_rule_in_run_fkey] | `recommendations_rule_in_run_fkey` | `recommendations_rule_in_run_fkey` | pass |
| integrity | compensation without a rule is refused [recommendations_compensation_needs_rule] | `recommendations_compensation_needs_rule` | `recommendations_compensation_needs_rule` | pass |
| integrity | compensation 0 with no rule is accepted (as decision.py allows) | `ok` | `ok` | pass |
| integrity | a rule result with an amount but not calculated is refused [rule_results_amount_only_if_calculated] | `rule_results_amount_only_if_calculated` | `rule_results_amount_only_if_calculated` | pass |
| integrity | negative compensation refused [recommendations_compensation_inr_check] | `recommendations_compensation_inr_check` | `recommendations_compensation_inr_check` | pass |
| integrity | citing this run's own evidence is accepted | `ok` | `ok` | pass |
| integrity | citing another investigation's evidence is refused [recommendations_evidence_same_run] | `recommendations_evidence_same_run` | `recommendations_evidence_same_run` | pass |
| integrity | citing evidence that does not exist is refused [recommendations_evidence_same_run] | `recommendations_evidence_same_run` | `recommendations_evidence_same_run` | pass |
| integrity | a lookup for a different reference than the run's bundle is refused [evidence_lookups_same_investigation_fkey] | `evidence_lookups_same_investigation_fkey` | `evidence_lookups_same_investigation_fkey` | pass |
| integrity | a lookup whose snapshot carries another evidence id is refused [evidence_lookups_record_matches] | `evidence_lookups_record_matches` | `evidence_lookups_record_matches` | pass |
| integrity | a successful lookup without a snapshot is refused [evidence_lookups_record_matches] | `evidence_lookups_record_matches` | `evidence_lookups_record_matches` | pass |
| integrity | a lookup without a bundle is refused (insert the bundle first) [evidence_lookups_same_investigation_fkey] | `evidence_lookups_same_investigation_fkey` | `evidence_lookups_same_investigation_fkey` | pass |
| integrity | the same evidence id twice in one run is refused [evidence_lookups_run_evidence] | `evidence_lookups_run_evidence` | `evidence_lookups_run_evidence` | pass |
| integrity | approval with one tick missing is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with no ticks is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with only two ticks is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with four ticks is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with ticks not an array is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with ticks as text is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | an override with one tick missing is refused [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| integrity | approval with all three ticks is accepted | `ok` | `ok` | pass |
| integrity | a rejection (escalation) needs no ticks | `ok` | `ok` | pass |
| integrity | approving a run that has no recommendation is refused [officer_decisions_needs_recommendation] | `officer_decisions_needs_recommendation` | `officer_decisions_needs_recommendation` | pass |
| integrity | officer through the API path: approval with a missing tick is refused by the database [officer_decisions_approval_needs_checks] | `officer_decisions_approval_needs_checks` | `officer_decisions_approval_needs_checks` | pass |
| money | mock_bank.core_banking.debit_amount is numeric(12,2) | `('numeric', 12, 2)` | `('numeric', 12, 2)` | pass |
| money | mock_bank.upi_switch.amount is numeric(12,2) | `('numeric', 12, 2)` | `('numeric', 12, 2)` | pass |
| money | public.intake_claims.amount is numeric(12,2) | `('numeric', 12, 2)` | `('numeric', 12, 2)` | pass |
| money | public.rule_results.amount_inr is numeric(12,2) | `('numeric', 12, 2)` | `('numeric', 12, 2)` | pass |
| money | public.recommendations.compensation_inr is numeric(12,2) | `('numeric', 12, 2)` | `('numeric', 12, 2)` | pass |
| money | no real, double precision or money column in the application schemas | `[]` | `[]` | pass |
| money | no other money-like column exists that this check does not cover | `[]` | `[]` | pass |
| append-only | audit_log update refused (owner) | `rejected:RaiseException` | `rejected:RaiseException` | pass |
| append-only | audit_log delete refused (owner) | `rejected:RaiseException` | `rejected:RaiseException` | pass |
| append-only | audit_log truncate refused (owner) | `rejected:RaiseException` | `rejected:RaiseException` | pass |
| append-only | officer_decisions update refused (owner) | `rejected:RaiseException` | `rejected:RaiseException` | pass |
| append-only | officer_decisions delete refused (owner) | `rejected:RaiseException` | `rejected:RaiseException` | pass |
| audit | a role change by an admin is logged | `True` | `True` | pass |

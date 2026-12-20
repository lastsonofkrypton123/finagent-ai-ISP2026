-- Migration 0001: enums and the fixed vocabulary (mirrors src/resolveupi/vocab.py).
create type public.officer_role  as enum ('officer', 'senior_officer', 'auditor', 'admin');
create type public.run_status    as enum ('recommendation', 'human_review', 'failed');
create type public.decision_kind as enum ('approved', 'rejected_escalate', 'overridden');

create table public.ref_root_causes (
  code text primary key,
  label text not null
);
create table public.ref_actions (
  code text primary key,
  label text not null
);

insert into public.ref_root_causes (code, label) values
  ('failed_and_auto_reversed_on_time', 'Failed and auto-reversed on time'),
  ('failed_and_reversed_late', 'Failed and reversed late'),
  ('failed_and_not_reversed', 'Failed and not reversed'),
  ('transaction_successful', 'Transaction successful'),
  ('transaction_pending', 'Transaction pending'),
  ('undetermined_missing_core_record', 'Missing core banking record'),
  ('undetermined_missing_switch_record', 'Missing UPI switch record'),
  ('undetermined_missing_npci_record', 'Missing NPCI record'),
  ('conflicting_records_amount', 'Records disagree on amount'),
  ('conflicting_records_status', 'Records disagree on status'),
  ('failed_and_not_reversed_category_ambiguous', 'Failed, not reversed, category ambiguous'),
  ('customer_disputes_authorisation', 'Customer disputes authorisation'),
  ('pending_beyond_deadline', 'Pending beyond deadline');

insert into public.ref_actions (code, label) values
  ('inform_customer_already_reversed', 'Inform customer: already reversed'),
  ('recommend_delay_compensation', 'Recommend delay compensation'),
  ('recommend_reversal_and_delay_compensation', 'Recommend reversal and delay compensation'),
  ('explain_to_customer_no_refund', 'Explain to customer: no refund due'),
  ('wait_and_inform_customer', 'Wait and inform customer'),
  ('escalate_missing_evidence', 'Escalate: missing evidence'),
  ('escalate_conflicting_records', 'Escalate: conflicting records'),
  ('escalate_ambiguous_category', 'Escalate: ambiguous category'),
  ('escalate_unauthorised_claim', 'Escalate: unauthorised claim'),
  ('escalate_status_unresolved', 'Escalate: status unresolved');
-- No escalation flag is stored here: whether a case must go to a person is decided by the code (decision.py must_escalate), not by this table.

-- Migration 0003: the three mock banking systems, same columns as data/mock/*.json (ADR 0007).
-- Schema mock_bank is NOT in the Supabase "Exposed schemas" list, so PostgREST cannot reach it.
create schema mock_bank;

create table mock_bank.core_banking (
  txn_ref text primary key check (txn_ref ~ '^TXN\d{4}[A-Z]{3}\d{4}$'),
  account_ref text not null, customer_ref text not null,
  debit_amount numeric(12,2) not null check (debit_amount >= 0), currency text not null default 'INR',
  debit_timestamp timestamptz not null,
  debit_status text not null,
  reversal_status text not null check (reversal_status in ('NONE', 'REVERSED')),
  reversal_timestamp timestamptz,
  source_id text not null default 'SRC-CBS',
  evidence_id text not null unique
);
create table mock_bank.upi_switch (
  txn_ref text primary key check (txn_ref ~ '^TXN\d{4}[A-Z]{3}\d{4}$'),
  rrn text not null, amount numeric(12,2) not null check (amount >= 0), currency text not null default 'INR',
  initiated_at timestamptz not null,
  payer_vpa text not null, payee_vpa text not null,
  status text not null check (status in ('SUCCESS', 'FAILURE', 'PENDING')),
  response_code text,
  source_id text not null default 'SRC-SWITCH',
  evidence_id text not null unique
);
create table mock_bank.npci_status (
  txn_ref text primary key check (txn_ref ~ '^TXN\d{4}[A-Z]{3}\d{4}$'),
  rrn text not null,
  npci_status text not null check (npci_status in ('SUCCESS', 'FAILURE', 'PENDING')),
  settlement_status text not null check (settlement_status in ('SETTLED', 'NOT_SETTLED', 'REVERSED')),
  settlement_date date,
  last_updated timestamptz not null,
  source_id text not null default 'SRC-NPCI',
  evidence_id text not null unique
);
-- No foreign key to complaints: a complaint may name a reference with no record on purpose (missing-record cases).
-- A missing record is the absence of a row. Conflicts and delays are stored as found, never repaired.

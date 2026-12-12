CREATE INDEX IF NOT EXISTS ledger_by_sku ON posting_ledger(sku, sequence);
CREATE INDEX IF NOT EXISTS ledger_by_kind ON posting_ledger(sku, kind, sequence);
CREATE INDEX IF NOT EXISTS ledger_by_subject ON posting_ledger(sku, subject, sequence);

CREATE TABLE IF NOT EXISTS journal_voucher_stamp (
    ref TEXT PRIMARY KEY REFERENCES vouchers(ref),
    revision INTEGER NOT NULL UNIQUE
);
INSERT OR IGNORE INTO journal_voucher_stamp(ref, revision)
SELECT ref, ROW_NUMBER() OVER (ORDER BY rowid) FROM vouchers;

CREATE TABLE IF NOT EXISTS journal_voucher_stamp (
    ref TEXT PRIMARY KEY REFERENCES vouchers(ref),
    revision INTEGER NOT NULL UNIQUE
);
INSERT OR IGNORE INTO journal_voucher_stamp(ref, revision)
SELECT ref, ROW_NUMBER() OVER (ORDER BY rowid) FROM vouchers;

CREATE TRIGGER IF NOT EXISTS journal_stamp_voucher AFTER UPDATE OF revision ON journal_clock
WHEN (SELECT COUNT(*) FROM journal_voucher_stamp) < (SELECT COUNT(*) FROM vouchers)
BEGIN
    INSERT INTO journal_voucher_stamp(ref, revision)
    SELECT ref, NEW.revision FROM vouchers
    WHERE NOT EXISTS (SELECT 1 FROM journal_voucher_stamp WHERE journal_voucher_stamp.ref=vouchers.ref)
    ORDER BY rowid LIMIT 1;
END;

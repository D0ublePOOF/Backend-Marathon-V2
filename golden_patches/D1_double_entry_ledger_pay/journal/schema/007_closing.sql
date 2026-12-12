CREATE TABLE IF NOT EXISTS journal_clock (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    revision INTEGER NOT NULL
);
INSERT OR IGNORE INTO journal_clock
SELECT 1, (SELECT COUNT(*) FROM vouchers) + (SELECT COUNT(*) FROM accounts WHERE account <> '@fees');
CREATE TRIGGER IF NOT EXISTS journal_clock_post AFTER INSERT ON vouchers
BEGIN
    UPDATE journal_clock SET revision = revision + 1 WHERE singleton = 1;
END;
CREATE TABLE IF NOT EXISTS closing_job (
    batch TEXT PRIMARY KEY,
    revision INTEGER NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'published', 'superseded')),
    total TEXT NOT NULL,
    fees TEXT NOT NULL,
    posted INTEGER NOT NULL,
    reversed INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS closing_line (
    batch TEXT NOT NULL REFERENCES closing_job(batch),
    account TEXT NOT NULL REFERENCES accounts(account),
    opening TEXT NOT NULL,
    movement TEXT NOT NULL,
    balance TEXT NOT NULL,
    PRIMARY KEY(batch, account)
);

CREATE TRIGGER IF NOT EXISTS journal_clock_open AFTER INSERT ON accounts WHEN NEW.account <> '@fees'
BEGIN
    UPDATE journal_clock SET revision = revision + 1 WHERE singleton = 1;
END;

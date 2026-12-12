CREATE TABLE IF NOT EXISTS settlement_receipts (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    batch TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    reply TEXT NOT NULL,
    PRIMARY KEY(lane, subscriber, batch)
);

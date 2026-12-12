CREATE TABLE IF NOT EXISTS bank_difference (
    batch TEXT NOT NULL,
    upload TEXT NOT NULL,
    account TEXT NOT NULL,
    expected TEXT,
    actual TEXT,
    kind TEXT NOT NULL CHECK (kind IN ('missing', 'unexpected', 'amount')),
    difference TEXT NOT NULL,
    PRIMARY KEY (batch, upload, account),
    FOREIGN KEY (batch, upload) REFERENCES bank_upload(batch, upload)
);

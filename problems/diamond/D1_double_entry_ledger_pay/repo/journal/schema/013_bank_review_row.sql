CREATE TABLE IF NOT EXISTS bank_review_row (
    batch TEXT NOT NULL,
    upload TEXT NOT NULL,
    account TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('ack','carry')),
    PRIMARY KEY (batch, upload, account),
    FOREIGN KEY (batch, upload) REFERENCES bank_review(batch, upload)
);

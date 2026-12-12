CREATE TABLE IF NOT EXISTS bank_upload_row (
    batch TEXT NOT NULL,
    upload TEXT NOT NULL,
    account TEXT NOT NULL,
    balance TEXT NOT NULL,
    row_no INTEGER NOT NULL,
    PRIMARY KEY (batch, upload, account),
    UNIQUE (batch, upload, row_no),
    FOREIGN KEY (batch, upload) REFERENCES bank_upload(batch, upload)
);

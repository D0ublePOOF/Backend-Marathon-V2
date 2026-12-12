CREATE TABLE IF NOT EXISTS bank_review (
    batch TEXT NOT NULL,
    upload TEXT NOT NULL,
    review TEXT NOT NULL,
    revision INTEGER NOT NULL,
    comment TEXT NOT NULL,
    digest TEXT NOT NULL,
    PRIMARY KEY (batch, upload),
    FOREIGN KEY (batch, upload) REFERENCES bank_upload(batch, upload)
);

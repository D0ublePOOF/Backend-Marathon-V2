CREATE TABLE IF NOT EXISTS bank_upload (
    batch TEXT NOT NULL REFERENCES closing_job(batch),
    upload TEXT NOT NULL,
    revision INTEGER NOT NULL,
    digest TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'matched', 'exceptions', 'superseded')),
    PRIMARY KEY (batch, upload)
);
CREATE INDEX IF NOT EXISTS bank_upload_by_state ON bank_upload(state, batch, upload);

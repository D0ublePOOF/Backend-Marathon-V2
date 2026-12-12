CREATE TABLE IF NOT EXISTS remit_desk (
    kind TEXT NOT NULL,
    ticket TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY(kind,ticket)
);

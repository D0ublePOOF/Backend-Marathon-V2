CREATE TABLE IF NOT EXISTS remit_desk (
    kind TEXT NOT NULL,
    ticket TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY(kind,ticket)
);
CREATE TABLE IF NOT EXISTS remit_roll (
    ticket TEXT PRIMARY KEY,
    parent TEXT REFERENCES remit_roll(ticket),
    identity TEXT NOT NULL,
    summary TEXT NOT NULL,
    history TEXT NOT NULL,
    movements TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS remit_ancestry ON remit_roll(parent);

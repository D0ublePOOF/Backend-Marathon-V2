CREATE TABLE IF NOT EXISTS legs (
    ref TEXT NOT NULL REFERENCES vouchers(ref),
    position INTEGER NOT NULL,
    account TEXT NOT NULL REFERENCES accounts(account),
    delta INTEGER NOT NULL,
    PRIMARY KEY(ref, position)
);

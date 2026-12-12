CREATE TABLE IF NOT EXISTS vouchers (
    ref TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('P', 'R')),
    payer TEXT NOT NULL REFERENCES accounts(account),
    payee TEXT NOT NULL REFERENCES accounts(account),
    amount INTEGER NOT NULL,
    fee INTEGER NOT NULL,
    origin TEXT UNIQUE REFERENCES vouchers(ref)
);

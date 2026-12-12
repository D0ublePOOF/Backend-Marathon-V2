CREATE TABLE IF NOT EXISTS flag_receipts (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, signature TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY(tenant,ticket)
);

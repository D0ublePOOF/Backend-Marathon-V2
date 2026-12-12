CREATE TABLE IF NOT EXISTS statement_seal (
    tenant TEXT NOT NULL,
    period TEXT NOT NULL,
    seal TEXT NOT NULL,
    signature TEXT NOT NULL,
    statement TEXT NOT NULL,
    PRIMARY KEY(tenant,seal)
);
CREATE INDEX IF NOT EXISTS statement_period_history ON statement_seal(tenant,period);

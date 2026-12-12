CREATE TABLE IF NOT EXISTS maintenance_receipt (
    tenant TEXT NOT NULL,
    ticket TEXT NOT NULL,
    signature TEXT NOT NULL,
    answer TEXT NOT NULL,
    PRIMARY KEY (tenant,ticket)
);
CREATE TABLE IF NOT EXISTS billing_review (
    id INTEGER PRIMARY KEY,
    tenant TEXT NOT NULL,
    period TEXT NOT NULL,
    revision INTEGER NOT NULL,
    ticket TEXT NOT NULL,
    prior_units INTEGER NOT NULL,
    actual_units INTEGER NOT NULL,
    UNIQUE (tenant,ticket)
);
CREATE INDEX IF NOT EXISTS billing_review_period ON billing_review(tenant,period,id);

CREATE TABLE IF NOT EXISTS cycle_terms (
    tenant TEXT NOT NULL,
    period TEXT NOT NULL,
    terms TEXT NOT NULL,
    PRIMARY KEY (tenant,period)
);
CREATE TABLE IF NOT EXISTS period_clock (
    tenant TEXT NOT NULL,
    period TEXT NOT NULL,
    revision INTEGER NOT NULL,
    PRIMARY KEY (tenant,period)
);

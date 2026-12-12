CREATE TABLE IF NOT EXISTS schedule_patrol (
    tenant TEXT PRIMARY KEY REFERENCES tenants(tenant),
    epoch INTEGER NOT NULL DEFAULT 0, next_due INTEGER,
    owner TEXT, cutoff INTEGER, started INTEGER, expires INTEGER,
    CHECK ((owner IS NULL) = (cutoff IS NULL) AND (owner IS NULL) = (expires IS NULL) AND (owner IS NULL) = (started IS NULL))
);
CREATE TABLE IF NOT EXISTS schedule_patrol_receipt (
    tenant TEXT NOT NULL REFERENCES schedule_patrol(tenant), epoch INTEGER NOT NULL,
    owner TEXT NOT NULL, observed INTEGER NOT NULL, period_ms INTEGER NOT NULL DEFAULT 0, result TEXT NOT NULL,
    PRIMARY KEY (tenant,epoch)
);

CREATE TABLE IF NOT EXISTS collection_plan (
    tenant TEXT NOT NULL, plan TEXT NOT NULL, invoice TEXT NOT NULL, signature TEXT NOT NULL, receipt TEXT NOT NULL,
    PRIMARY KEY(tenant,plan), UNIQUE(tenant,invoice)
);
CREATE TABLE IF NOT EXISTS collection_payment (
    sequence INTEGER PRIMARY KEY, tenant TEXT NOT NULL, reference TEXT NOT NULL, plan TEXT NOT NULL,
    minor TEXT NOT NULL, receipt TEXT NOT NULL, reversed INTEGER NOT NULL DEFAULT 0,
    UNIQUE(tenant,reference)
);

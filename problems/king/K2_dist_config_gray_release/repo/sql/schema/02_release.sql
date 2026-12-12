CREATE TABLE IF NOT EXISTS releases(tenant TEXT NOT NULL REFERENCES tenants,
    release INTEGER NOT NULL,
    label TEXT NOT NULL,
    PRIMARY KEY(tenant,release));

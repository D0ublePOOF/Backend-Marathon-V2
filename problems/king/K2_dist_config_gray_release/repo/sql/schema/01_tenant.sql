CREATE TABLE IF NOT EXISTS tenants(tenant TEXT PRIMARY KEY,
    profile TEXT NOT NULL,
    defaults TEXT NOT NULL,
    generation INTEGER NOT NULL);

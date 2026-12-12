CREATE TABLE IF NOT EXISTS changes(tenant TEXT NOT NULL REFERENCES tenants,
    request TEXT NOT NULL,
    action TEXT NOT NULL,
    signature TEXT NOT NULL,
    result TEXT NOT NULL,
    generation INTEGER NOT NULL,
    PRIMARY KEY(tenant,request),
    FOREIGN KEY(tenant,generation) REFERENCES plans);

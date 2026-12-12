CREATE TABLE IF NOT EXISTS checkpoints (
    tenant TEXT NOT NULL REFERENCES tenants,
    request TEXT NOT NULL,
    target INTEGER NOT NULL,
    witness TEXT NOT NULL,
    PRIMARY KEY (tenant, request),
    FOREIGN KEY (tenant, target) REFERENCES plans(tenant, generation)
);

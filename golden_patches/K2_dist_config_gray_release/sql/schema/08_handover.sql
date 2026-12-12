CREATE TABLE IF NOT EXISTS handovers (
    tenant TEXT NOT NULL,
    request TEXT NOT NULL,
    generation INTEGER NOT NULL,
    result TEXT NOT NULL,
    PRIMARY KEY (tenant, request),
    FOREIGN KEY (tenant, request) REFERENCES checkpoints(tenant, request),
    FOREIGN KEY (tenant, generation) REFERENCES plans(tenant, generation)
);

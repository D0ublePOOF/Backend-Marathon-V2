CREATE TABLE IF NOT EXISTS sample_manifest (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, target INTEGER NOT NULL, next_weight INTEGER NOT NULL,
    identity TEXT NOT NULL, packet TEXT NOT NULL, witness TEXT NOT NULL,
    PRIMARY KEY(tenant,ticket), FOREIGN KEY(tenant,target) REFERENCES plans(tenant,generation)
);
CREATE TABLE IF NOT EXISTS sample_approval (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, request TEXT NOT NULL,
    identity TEXT NOT NULL, reply TEXT NOT NULL,
    PRIMARY KEY(tenant,request), UNIQUE(tenant,ticket),
    FOREIGN KEY(tenant,ticket) REFERENCES sample_manifest(tenant,ticket)
);
CREATE TABLE IF NOT EXISTS sample_index (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, stamp TEXT NOT NULL, entries TEXT NOT NULL, rebuilds INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(tenant,ticket), FOREIGN KEY(tenant,ticket) REFERENCES sample_manifest(tenant,ticket)
);

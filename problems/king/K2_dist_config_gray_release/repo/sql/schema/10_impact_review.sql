CREATE TABLE IF NOT EXISTS impact_review (
    tenant TEXT NOT NULL, request TEXT NOT NULL, sample TEXT NOT NULL, checkpoint TEXT NOT NULL,
    source INTEGER NOT NULL, destination INTEGER NOT NULL, witness TEXT NOT NULL,
    environment TEXT NOT NULL, application TEXT NOT NULL, stamp TEXT NOT NULL,
    PRIMARY KEY(tenant,request),
    FOREIGN KEY(tenant,sample) REFERENCES sample_manifest(tenant,ticket),
    FOREIGN KEY(tenant,checkpoint) REFERENCES checkpoints(tenant,request),
    FOREIGN KEY(tenant,source) REFERENCES plans(tenant,generation),
    FOREIGN KEY(tenant,destination) REFERENCES plans(tenant,generation)
);
CREATE TABLE IF NOT EXISTS impact_summary (
    tenant TEXT NOT NULL, request TEXT NOT NULL, report TEXT NOT NULL, repairs INTEGER NOT NULL,
    PRIMARY KEY(tenant,request), FOREIGN KEY(tenant,request) REFERENCES impact_review(tenant,request)
);
CREATE TABLE IF NOT EXISTS impact_execution (
    tenant TEXT NOT NULL, request TEXT NOT NULL, generation INTEGER NOT NULL, plan TEXT NOT NULL,
    PRIMARY KEY(tenant,request), FOREIGN KEY(tenant,request) REFERENCES impact_review(tenant,request),
    FOREIGN KEY(tenant,generation) REFERENCES plans(tenant,generation)
);

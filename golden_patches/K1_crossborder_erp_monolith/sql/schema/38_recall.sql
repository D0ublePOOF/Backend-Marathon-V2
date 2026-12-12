CREATE TABLE IF NOT EXISTS recall_form (
    tenant TEXT NOT NULL REFERENCES merchants(tenant),
    claim TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    notice TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY (tenant, claim, version),
    UNIQUE (tenant, claim, notice)
);

CREATE TABLE IF NOT EXISTS recall_seal (
    tenant TEXT NOT NULL,
    claim TEXT NOT NULL,
    edition TEXT NOT NULL,
    serial INTEGER NOT NULL CHECK (serial >= 1),
    version INTEGER NOT NULL,
    document TEXT NOT NULL,
    PRIMARY KEY (tenant, claim, edition),
    UNIQUE (tenant, claim, serial),
    FOREIGN KEY (tenant, claim, version) REFERENCES recall_form(tenant, claim, version)
);

CREATE TABLE IF NOT EXISTS recall_posting (
    tenant TEXT NOT NULL,
    claim TEXT NOT NULL,
    edition TEXT NOT NULL,
    delivery TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY (tenant, claim, edition),
    UNIQUE (tenant, delivery),
    FOREIGN KEY (tenant, claim, edition) REFERENCES recall_seal(tenant, claim, edition)
);

CREATE TABLE IF NOT EXISTS recall_acknowledgement (
    tenant TEXT NOT NULL,
    claim TEXT NOT NULL,
    edition TEXT NOT NULL,
    PRIMARY KEY (tenant, claim, edition),
    FOREIGN KEY (tenant, claim, edition) REFERENCES recall_posting(tenant, claim, edition)
);

DROP TRIGGER IF EXISTS recall_superseded_ack;

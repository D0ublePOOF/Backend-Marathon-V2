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

CREATE TRIGGER IF NOT EXISTS recall_superseded_ack AFTER INSERT ON recall_posting
BEGIN
    INSERT OR IGNORE INTO recall_acknowledgement(tenant,claim,edition)
      SELECT prev.tenant,prev.claim,prev.edition
      FROM recall_seal cur
      JOIN recall_seal prev ON prev.tenant=cur.tenant AND prev.claim=cur.claim AND prev.serial=cur.serial-1
      JOIN recall_posting paid ON paid.tenant=prev.tenant AND paid.claim=prev.claim AND paid.edition=prev.edition
      WHERE cur.tenant=NEW.tenant AND cur.claim=NEW.claim AND cur.edition=NEW.edition;
END;

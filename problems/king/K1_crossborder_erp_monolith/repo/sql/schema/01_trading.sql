CREATE TABLE IF NOT EXISTS merchants (tenant TEXT PRIMARY KEY,
    revision INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS bins (tenant TEXT NOT NULL REFERENCES merchants,
    warehouse TEXT NOT NULL,
    on_hand INTEGER NOT NULL CHECK(on_hand>=0),
    PRIMARY KEY(tenant,warehouse));

CREATE TABLE IF NOT EXISTS sales (tenant TEXT NOT NULL REFERENCES merchants,
    doc TEXT NOT NULL,
    units INTEGER NOT NULL,
    rate TEXT NOT NULL,
    unit_minor TEXT NOT NULL,
    lane TEXT NOT NULL,
    total TEXT NOT NULL,
    returned INTEGER DEFAULT 0 NOT NULL,
    PRIMARY KEY(tenant,doc));

CREATE TABLE IF NOT EXISTS dispatches (tenant TEXT NOT NULL,
    doc TEXT NOT NULL,
    seq INTEGER NOT NULL,
    warehouse TEXT NOT NULL,
    units INTEGER NOT NULL,
    credited INTEGER DEFAULT 0 NOT NULL,
    PRIMARY KEY(tenant,doc,seq),
    FOREIGN KEY(tenant,doc) REFERENCES sales);

CREATE TABLE IF NOT EXISTS returns (tenant TEXT NOT NULL,
    ref TEXT NOT NULL,
    doc TEXT NOT NULL,
    units INTEGER NOT NULL,
    amount TEXT NOT NULL,
    PRIMARY KEY(tenant,ref),
    FOREIGN KEY(tenant,doc) REFERENCES sales);

CREATE TABLE IF NOT EXISTS refund_payout (
    tenant TEXT NOT NULL, doc TEXT NOT NULL, currency TEXT NOT NULL,
    exact_total TEXT NOT NULL, paid TEXT NOT NULL,
    PRIMARY KEY (tenant, doc, currency),
    FOREIGN KEY (tenant, doc) REFERENCES sales(tenant, doc)
);
CREATE TABLE IF NOT EXISTS offline_refund (
    tenant TEXT NOT NULL, device TEXT NOT NULL, seq TEXT NOT NULL,
    ref TEXT NOT NULL, signature TEXT NOT NULL,
    PRIMARY KEY (tenant, device, seq),
    UNIQUE (tenant, ref),
    FOREIGN KEY (tenant, ref) REFERENCES returns(tenant, ref)
);

CREATE TABLE IF NOT EXISTS scan_sheets (
    tenant TEXT NOT NULL, device TEXT NOT NULL, sheet TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY(tenant,device,sheet), FOREIGN KEY(tenant) REFERENCES merchants(tenant)
);
CREATE TABLE IF NOT EXISTS scan_cuts (
    tenant TEXT NOT NULL, device TEXT NOT NULL, cut TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY(tenant,device,cut), FOREIGN KEY(tenant) REFERENCES merchants(tenant)
);

CREATE TABLE IF NOT EXISTS postings (id INTEGER PRIMARY KEY,
    tenant TEXT NOT NULL REFERENCES merchants,
    doc TEXT NOT NULL,
    kind TEXT NOT NULL,
    amount TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS receipts (tenant TEXT NOT NULL REFERENCES merchants,
    kind TEXT NOT NULL,
    ref TEXT NOT NULL,
    signature TEXT NOT NULL,
    response TEXT NOT NULL,
    PRIMARY KEY(tenant,kind,ref));

CREATE TABLE IF NOT EXISTS moves (id INTEGER PRIMARY KEY,
    tenant TEXT NOT NULL REFERENCES merchants,
    warehouse TEXT NOT NULL,
    ref TEXT NOT NULL,
    units INTEGER NOT NULL,
    reason TEXT NOT NULL);

CREATE INDEX IF NOT EXISTS postings_daybook ON postings(tenant,kind,id);
CREATE INDEX IF NOT EXISTS field_moves ON moves(tenant,warehouse,id);

CREATE TABLE IF NOT EXISTS settlements (
    tenant TEXT NOT NULL REFERENCES merchants,
    ref TEXT NOT NULL,
    destination TEXT NOT NULL,
    rate TEXT NOT NULL,
    variance TEXT NOT NULL,
    revision INTEGER NOT NULL,
    PRIMARY KEY(tenant,ref),
    FOREIGN KEY(tenant,ref) REFERENCES returns(tenant,ref),
    FOREIGN KEY(tenant,destination) REFERENCES bins(tenant,warehouse)
);

CREATE TABLE IF NOT EXISTS settlement_amendment (
    tenant TEXT NOT NULL, memo TEXT NOT NULL, ref TEXT NOT NULL,
    signature TEXT NOT NULL, response TEXT NOT NULL, revision INTEGER NOT NULL,
    PRIMARY KEY (tenant, memo),
    UNIQUE (tenant, revision),
    FOREIGN KEY (tenant, ref) REFERENCES settlements(tenant, ref)
);
CREATE INDEX IF NOT EXISTS settlement_amendment_by_receipt ON settlement_amendment(tenant,ref,revision);

CREATE TABLE IF NOT EXISTS freight_notes (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, signature TEXT NOT NULL,
    receipt TEXT NOT NULL, withdrawn INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(tenant,ticket)
);

CREATE TABLE IF NOT EXISTS bank_statement (
    tenant TEXT NOT NULL, statement TEXT NOT NULL, packet TEXT NOT NULL,
    book_revision INTEGER NOT NULL, spec TEXT NOT NULL, faces TEXT NOT NULL,
    PRIMARY KEY (tenant, statement),
    FOREIGN KEY (tenant, packet) REFERENCES clearance_packets (tenant, packet)
);

CREATE TABLE IF NOT EXISTS bank_version (
    tenant TEXT NOT NULL, statement TEXT NOT NULL, generation INTEGER NOT NULL,
    decision TEXT, signature TEXT NOT NULL, report TEXT NOT NULL,
    PRIMARY KEY (tenant, statement, generation),
    UNIQUE (tenant, statement, decision),
    FOREIGN KEY (tenant, statement) REFERENCES bank_statement (tenant, statement)
);

CREATE TABLE IF NOT EXISTS bank_applied (
    tenant TEXT NOT NULL, flow TEXT NOT NULL, currency TEXT NOT NULL,
    ref TEXT NOT NULL, statement TEXT NOT NULL, line TEXT NOT NULL, minor TEXT NOT NULL,
    PRIMARY KEY (tenant, flow, currency, ref),
    FOREIGN KEY (tenant, statement) REFERENCES bank_statement (tenant, statement)
);

CREATE TABLE IF NOT EXISTS lot_event (
    tenant TEXT NOT NULL REFERENCES merchants(tenant),
    seq INTEGER NOT NULL CHECK(seq >= 1),
    ticket TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY(tenant, seq),
    UNIQUE(tenant, ticket)
);

CREATE TABLE IF NOT EXISTS origin_notices (
    tenant TEXT NOT NULL REFERENCES merchants,
    book TEXT NOT NULL,
    known INTEGER NOT NULL,
    notice TEXT NOT NULL,
    root TEXT NOT NULL,
    replaces TEXT,
    event TEXT NOT NULL,
    PRIMARY KEY (tenant, book, known),
    UNIQUE (tenant, book, notice)
);
CREATE INDEX IF NOT EXISTS origin_notice_chain ON origin_notices(tenant, book, root, known);

CREATE TABLE IF NOT EXISTS origin_seal_cutoffs (
    tenant TEXT NOT NULL,
    packet TEXT NOT NULL,
    book TEXT NOT NULL,
    known INTEGER NOT NULL,
    PRIMARY KEY (tenant, packet, book),
    FOREIGN KEY (tenant, packet) REFERENCES clearance_packets(tenant, packet)
);

CREATE TABLE IF NOT EXISTS origin_certificates (
    tenant TEXT NOT NULL,
    packet TEXT NOT NULL,
    sheet TEXT NOT NULL,
    request TEXT NOT NULL,
    document TEXT NOT NULL,
    PRIMARY KEY (tenant, packet, sheet),
    FOREIGN KEY (tenant, packet) REFERENCES clearance_packets(tenant, packet)
);

-- Both the current desk and the old sealed-folder importer can create a sealed packet.
CREATE TRIGGER IF NOT EXISTS origin_cutoff_on_seal AFTER UPDATE OF state ON clearance_packets
WHEN OLD.state <> 'sealed' AND NEW.state = 'sealed'
BEGIN
    INSERT OR IGNORE INTO origin_seal_cutoffs(tenant, packet, book, known)
    SELECT NEW.tenant, NEW.packet, book, MAX(known) FROM origin_notices
    WHERE tenant = NEW.tenant GROUP BY book;
END;

CREATE TRIGGER IF NOT EXISTS origin_cutoff_on_import AFTER INSERT ON clearance_packets
WHEN NEW.state = 'sealed'
BEGIN
    INSERT OR IGNORE INTO origin_seal_cutoffs(tenant, packet, book, known)
    SELECT NEW.tenant, NEW.packet, book, MAX(known) FROM origin_notices
    WHERE tenant = NEW.tenant GROUP BY book;
END;

CREATE TABLE IF NOT EXISTS clearance_packets (
    tenant TEXT NOT NULL REFERENCES merchants,
    packet TEXT NOT NULL,
    book_revision INTEGER NOT NULL,
    digest TEXT NOT NULL,
    payload TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('review', 'sealed')),
    sealed_revision INTEGER,
    PRIMARY KEY (tenant, packet)
);
CREATE INDEX IF NOT EXISTS clearance_revisions
    ON clearance_packets(tenant, book_revision, packet);

CREATE TABLE IF NOT EXISTS clearance_periods (
    tenant TEXT NOT NULL, packet TEXT NOT NULL, first_day TEXT NOT NULL, last_day TEXT NOT NULL,
    known INTEGER NOT NULL, report TEXT NOT NULL, PRIMARY KEY(tenant,packet),
    FOREIGN KEY(tenant,packet) REFERENCES clearance_packets(tenant,packet)
);

CREATE TABLE IF NOT EXISTS clearance_events (
    tenant TEXT NOT NULL,
    packet TEXT NOT NULL,
    phase TEXT NOT NULL CHECK(phase IN ('draft', 'seal')),
    station TEXT NOT NULL,
    revision INTEGER NOT NULL,
    PRIMARY KEY(tenant, packet, phase),
    FOREIGN KEY(tenant, packet) REFERENCES clearance_packets(tenant,packet)
);

CREATE TABLE IF NOT EXISTS clearance_evidence (
    tenant TEXT NOT NULL,
    packet TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    bucket TEXT NOT NULL CHECK (bucket IN ('sale', 'return', 'settlement', 'move')),
    contents TEXT NOT NULL,
    PRIMARY KEY (tenant, packet, ordinal),
    FOREIGN KEY (tenant, packet) REFERENCES clearance_packets(tenant, packet)
);

CREATE TABLE IF NOT EXISTS clearance_evidence_book (
    tenant TEXT NOT NULL,
    packet TEXT NOT NULL,
    receipt TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (tenant, packet),
    FOREIGN KEY (tenant, packet) REFERENCES clearance_packets(tenant, packet)
);

CREATE TABLE IF NOT EXISTS dock_closeout (
    tenant TEXT NOT NULL REFERENCES merchants,
    closeout TEXT NOT NULL,
    base_revision INTEGER NOT NULL,
    revision INTEGER NOT NULL,
    input TEXT NOT NULL,
    variance TEXT NOT NULL,
    station TEXT NOT NULL,
    PRIMARY KEY(tenant, closeout)
);

CREATE TABLE IF NOT EXISTS dock_closeout_slip (
    tenant TEXT NOT NULL,
    closeout TEXT NOT NULL,
    line INTEGER NOT NULL,
    ref TEXT NOT NULL,
    destination TEXT NOT NULL,
    rate TEXT NOT NULL,
    variance TEXT NOT NULL,
    units INTEGER NOT NULL,
    PRIMARY KEY(tenant, closeout, line),
    UNIQUE(tenant, ref),
    FOREIGN KEY(tenant, closeout) REFERENCES dock_closeout(tenant, closeout),
    FOREIGN KEY(tenant, ref) REFERENCES settlements(tenant, ref)
);

CREATE TABLE IF NOT EXISTS dock_closeout_movement (
    tenant TEXT NOT NULL,
    closeout TEXT NOT NULL,
    line INTEGER NOT NULL,
    source TEXT NOT NULL,
    destination TEXT NOT NULL,
    units INTEGER NOT NULL,
    PRIMARY KEY(tenant,closeout,line,source),
    FOREIGN KEY(tenant,closeout,line) REFERENCES dock_closeout_slip(tenant,closeout,line)
);

CREATE TABLE IF NOT EXISTS closeout_recovery (
    tenant TEXT NOT NULL,
    closeout TEXT NOT NULL,
    recovery TEXT NOT NULL,
    base_revision INTEGER NOT NULL,
    revision INTEGER NOT NULL,
    reason TEXT NOT NULL,
    variance TEXT NOT NULL,
    signature TEXT NOT NULL,
    station TEXT NOT NULL,
    PRIMARY KEY (tenant, recovery),
    UNIQUE (tenant, closeout),
    FOREIGN KEY (tenant, closeout) REFERENCES dock_closeout(tenant, closeout)
);

CREATE TABLE IF NOT EXISTS closeout_recovery_leg (
    tenant TEXT NOT NULL,
    recovery TEXT NOT NULL,
    line INTEGER NOT NULL,
    sequence INTEGER NOT NULL,
    warehouse TEXT NOT NULL,
    units INTEGER NOT NULL,
    PRIMARY KEY (tenant, recovery, line, sequence),
    FOREIGN KEY (tenant, recovery) REFERENCES closeout_recovery(tenant, recovery)
);

CREATE TABLE IF NOT EXISTS closeout_recovery_value (
    tenant TEXT NOT NULL,
    recovery TEXT NOT NULL,
    line INTEGER NOT NULL,
    ref TEXT NOT NULL,
    variance TEXT NOT NULL,
    PRIMARY KEY (tenant, recovery, line),
    FOREIGN KEY (tenant, recovery) REFERENCES closeout_recovery(tenant, recovery)
);

CREATE TABLE IF NOT EXISTS recount_batch (
 tenant TEXT NOT NULL,
 packet TEXT NOT NULL,
 recount TEXT NOT NULL,
 revision INTEGER NOT NULL,
 digest TEXT NOT NULL,
 identity TEXT NOT NULL,
 state TEXT NOT NULL CHECK (state IN ('review','matched','differences','superseded')),
 total_expected TEXT NOT NULL,
 total_observed TEXT NOT NULL,
 PRIMARY KEY (tenant,packet,recount),
 FOREIGN KEY (tenant,packet) REFERENCES clearance_packets (tenant,packet)
);

CREATE TABLE IF NOT EXISTS recount_row (
 tenant TEXT NOT NULL,
 packet TEXT NOT NULL,
 recount TEXT NOT NULL,
 warehouse TEXT NOT NULL,
 expected TEXT,
 observed TEXT,
 difference TEXT NOT NULL,
 kind TEXT NOT NULL CHECK (kind IN ('missing','unexpected','count','aligned')),
 PRIMARY KEY (tenant,packet,recount,warehouse),
 FOREIGN KEY (tenant,packet,recount) REFERENCES recount_batch (tenant,packet,recount)
);

CREATE TABLE IF NOT EXISTS recount_audit (
 tenant TEXT NOT NULL,
 packet TEXT NOT NULL,
 recount TEXT NOT NULL,
 stage TEXT NOT NULL CHECK (stage IN ('stage','approve')),
 station TEXT NOT NULL,
 revision INTEGER NOT NULL,
 PRIMARY KEY (tenant,packet,recount,stage),
 FOREIGN KEY (tenant,packet,recount) REFERENCES recount_batch (tenant,packet,recount)
);

CREATE TABLE IF NOT EXISTS customs_handoff (
    tenant TEXT NOT NULL REFERENCES merchants,
    handoff TEXT NOT NULL,
    packet TEXT NOT NULL,
    recount TEXT NOT NULL,
    revision INTEGER NOT NULL,
    digest TEXT NOT NULL,
    document TEXT NOT NULL,
    station TEXT NOT NULL,
    PRIMARY KEY (tenant,handoff),
    FOREIGN KEY (tenant,packet,recount) REFERENCES recount_batch(tenant,packet,recount)
);

CREATE TABLE IF NOT EXISTS customs_handoff_ack (
    tenant TEXT NOT NULL,
    handoff TEXT NOT NULL,
    revision INTEGER NOT NULL,
    digest TEXT NOT NULL,
    note TEXT NOT NULL,
    station TEXT NOT NULL,
    PRIMARY KEY (tenant,handoff),
    FOREIGN KEY (tenant,handoff) REFERENCES customs_handoff(tenant,handoff)
);

CREATE TABLE IF NOT EXISTS production_handoff (
    tenant TEXT NOT NULL,
    manifest TEXT NOT NULL,
    signature TEXT NOT NULL,
    result TEXT NOT NULL,
    PRIMARY KEY(tenant,manifest)
);
CREATE TABLE IF NOT EXISTS production_release (
    tenant TEXT NOT NULL,
    manifest TEXT NOT NULL,
    schedule TEXT NOT NULL,
    revision INTEGER NOT NULL,
    period TEXT NOT NULL,
    due INTEGER NOT NULL,
    seal TEXT NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY(tenant,manifest,position),
    UNIQUE(tenant,schedule,revision,period)
);

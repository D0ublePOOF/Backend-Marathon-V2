CREATE TABLE IF NOT EXISTS cycle_calendar (
    tenant TEXT NOT NULL,
    schedule TEXT NOT NULL,
    revision INTEGER NOT NULL,
    definition TEXT NOT NULL,
    PRIMARY KEY(tenant,schedule,revision)
);
CREATE INDEX IF NOT EXISTS cycle_calendar_latest ON cycle_calendar(tenant,schedule,revision DESC);

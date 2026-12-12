CREATE TABLE IF NOT EXISTS night_run (
    tenant TEXT NOT NULL,
    run TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending','running','done','blocked')),
    fence INTEGER NOT NULL DEFAULT 0,
    owner TEXT,
    expires INTEGER,
    PRIMARY KEY(tenant,run)
);
CREATE TABLE IF NOT EXISTS night_step (
    tenant TEXT NOT NULL,
    run TEXT NOT NULL,
    place INTEGER NOT NULL,
    period TEXT NOT NULL,
    ticket TEXT NOT NULL,
    expect INTEGER NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending','done','blocked')),
    answer TEXT,
    PRIMARY KEY (tenant,run,place),
    UNIQUE (tenant,run,period),
    UNIQUE (tenant,run,ticket)
);
CREATE INDEX IF NOT EXISTS night_run_lease ON night_run(state,expires,tenant,run);

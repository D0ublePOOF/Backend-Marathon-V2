CREATE TABLE IF NOT EXISTS layers(tenant TEXT NOT NULL,
    release INTEGER NOT NULL,
    scope TEXT NOT NULL,
    target TEXT NOT NULL,
    fragment TEXT NOT NULL,
    PRIMARY KEY(tenant,release,scope,target),
    FOREIGN KEY(tenant,release) REFERENCES releases);

CREATE TABLE IF NOT EXISTS repair_batch (
    ticket TEXT PRIMARY KEY,
    identity TEXT NOT NULL,
    dialect TEXT NOT NULL CHECK (dialect IN ('scalar', 'byte'))
);
CREATE TABLE IF NOT EXISTS repair_item (
    ticket TEXT NOT NULL REFERENCES repair_batch(ticket),
    position INTEGER NOT NULL,
    doc TEXT NOT NULL,
    revision INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','leased','published','superseded')),
    attempt INTEGER NOT NULL DEFAULT 0,
    worker TEXT,
    receipt TEXT,
    expires INTEGER,
    PRIMARY KEY(ticket, doc),
    UNIQUE(ticket, position),
    FOREIGN KEY(doc, revision) REFERENCES revision(doc, rev),
    CHECK (state <> 'leased' OR (worker IS NOT NULL AND receipt IS NOT NULL AND expires IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS repair_candidates ON repair_item(ticket, state, expires, position);

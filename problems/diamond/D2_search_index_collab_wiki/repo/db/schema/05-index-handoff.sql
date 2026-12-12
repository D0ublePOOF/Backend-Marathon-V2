CREATE TABLE IF NOT EXISTS index_stamp (
    doc TEXT PRIMARY KEY REFERENCES doc(id),
    revision INTEGER NOT NULL,
    retired INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS index_handoff (
    ticket TEXT PRIMARY KEY,
    doc TEXT NOT NULL,
    revision INTEGER NOT NULL,
    dialect TEXT NOT NULL CHECK (dialect IN ('scalar', 'byte')),
    state TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'published', 'superseded')),
    FOREIGN KEY(doc, revision) REFERENCES revision(doc, rev)
);
CREATE INDEX IF NOT EXISTS handoff_by_revision ON index_handoff(doc, revision, state);
INSERT OR IGNORE INTO index_stamp(doc, revision, retired) SELECT id, rev, retired FROM doc;

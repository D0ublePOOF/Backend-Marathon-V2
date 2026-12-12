CREATE TABLE IF NOT EXISTS queue (
 seq INTEGER NOT NULL REFERENCES envelopes(seq), subscriber TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','leased','done','dead')),
 attempts INTEGER NOT NULL DEFAULT 0, generation INTEGER NOT NULL DEFAULT 0,
 owner TEXT, token TEXT, until_ms INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY(seq, subscriber)
);

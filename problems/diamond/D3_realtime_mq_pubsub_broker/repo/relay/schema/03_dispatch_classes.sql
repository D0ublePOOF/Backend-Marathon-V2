CREATE TABLE IF NOT EXISTS dispatch_envelope (
    seq INTEGER PRIMARY KEY REFERENCES envelopes(seq),
    color TEXT NOT NULL CHECK(color IN ('red','amber','green')),
    release_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS dispatch_progress (
    seq INTEGER NOT NULL,
    subscriber TEXT NOT NULL,
    due INTEGER NOT NULL,
    PRIMARY KEY(seq,subscriber),
    FOREIGN KEY(seq,subscriber) REFERENCES queue(seq,subscriber)
);
CREATE TABLE IF NOT EXISTS dispatch_cursor (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    slot INTEGER NOT NULL,
    PRIMARY KEY(lane,subscriber)
);
CREATE TABLE IF NOT EXISTS dispatch_policy (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    edition INTEGER NOT NULL,
    schedule TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber)
);
CREATE TABLE IF NOT EXISTS dispatch_receipt (
    seq INTEGER NOT NULL,
    subscriber TEXT NOT NULL,
    token TEXT NOT NULL,
    worker TEXT NOT NULL,
    generation INTEGER NOT NULL,
    attempt INTEGER NOT NULL,
    disposition TEXT NOT NULL,
    delay INTEGER NOT NULL,
    result TEXT NOT NULL,
    PRIMARY KEY(seq,subscriber,token),
    FOREIGN KEY(seq,subscriber) REFERENCES queue(seq,subscriber)
);
CREATE INDEX IF NOT EXISTS dispatch_due ON dispatch_progress(subscriber,due,seq);

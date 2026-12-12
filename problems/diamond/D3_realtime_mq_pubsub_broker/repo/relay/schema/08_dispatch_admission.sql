CREATE TABLE IF NOT EXISTS dispatch_gate (
    lane TEXT NOT NULL, subscriber TEXT NOT NULL, edition INTEGER NOT NULL, limits TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber)
);
CREATE TABLE IF NOT EXISTS dispatch_lifecycle (
    event INTEGER PRIMARY KEY, seq INTEGER NOT NULL, subscriber TEXT NOT NULL, lane TEXT NOT NULL,
    generation INTEGER NOT NULL, attempt INTEGER NOT NULL, event_kind TEXT NOT NULL CHECK(event_kind IN ('claimed','expired','deferred','settled','dead','redriven')),
    worker TEXT, clock INTEGER NOT NULL, available INTEGER NOT NULL,
    FOREIGN KEY(seq,subscriber) REFERENCES queue(seq,subscriber)
);
CREATE INDEX IF NOT EXISTS lifecycle_by_group ON dispatch_lifecycle(lane,subscriber,event);

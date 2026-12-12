CREATE TABLE IF NOT EXISTS dispatch_event (
    event INTEGER PRIMARY KEY, lane TEXT NOT NULL, subscriber TEXT NOT NULL,
    seq INTEGER NOT NULL, generation INTEGER NOT NULL, attempt INTEGER NOT NULL,
    kind TEXT NOT NULL, actor TEXT NOT NULL, at INTEGER NOT NULL, detail TEXT NOT NULL,
    FOREIGN KEY(seq,subscriber) REFERENCES queue(seq,subscriber)
);
CREATE INDEX IF NOT EXISTS dispatch_event_scope ON dispatch_event(lane,subscriber,event);

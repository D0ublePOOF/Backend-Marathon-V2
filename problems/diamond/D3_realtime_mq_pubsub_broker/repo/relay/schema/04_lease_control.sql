CREATE TABLE IF NOT EXISTS dispatch_control (
    seq INTEGER NOT NULL, subscriber TEXT NOT NULL,
    generation INTEGER NOT NULL, attempt INTEGER NOT NULL, version INTEGER NOT NULL,
    PRIMARY KEY(seq,subscriber), FOREIGN KEY(seq,subscriber) REFERENCES queue(seq,subscriber)
);

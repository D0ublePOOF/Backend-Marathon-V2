CREATE TABLE IF NOT EXISTS dispatch_operation (
    lane TEXT NOT NULL, subscriber TEXT NOT NULL, id TEXT NOT NULL,
    identity TEXT NOT NULL, response TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber,id)
);

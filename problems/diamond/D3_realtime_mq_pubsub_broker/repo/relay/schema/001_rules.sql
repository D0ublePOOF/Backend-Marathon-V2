CREATE TABLE IF NOT EXISTS rules (
 lane TEXT NOT NULL, subscriber TEXT NOT NULL, pattern TEXT NOT NULL,
 PRIMARY KEY(lane, subscriber, pattern)
);

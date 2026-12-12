CREATE TABLE IF NOT EXISTS press_pilot (
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY(kind,id)
);
CREATE TABLE IF NOT EXISTS press_edition (
    issue TEXT PRIMARY KEY,
    request TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS press_correction (
    issue TEXT NOT NULL,
    ticket TEXT NOT NULL,
    request TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY(issue,ticket)
);
CREATE TABLE IF NOT EXISTS press_impression (
    issue TEXT NOT NULL,
    proof TEXT NOT NULL,
    evidence TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY(issue,proof)
);

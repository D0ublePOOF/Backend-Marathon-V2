CREATE TABLE IF NOT EXISTS duty_pilot (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber,kind,name)
);
CREATE TABLE IF NOT EXISTS duty_plan (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    name TEXT NOT NULL,
    identity TEXT NOT NULL,
    receipt TEXT NOT NULL,
    history TEXT NOT NULL,
    cuts TEXT NOT NULL,
    current TEXT NOT NULL,
    seal_base INTEGER,
    PRIMARY KEY(lane,subscriber,name)
);
CREATE TABLE IF NOT EXISTS duty_log (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    plan TEXT NOT NULL,
    version INTEGER NOT NULL,
    ticket TEXT,
    identity TEXT NOT NULL,
    state TEXT NOT NULL,
    entry TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber,plan,version),
    UNIQUE(lane,subscriber,plan,ticket)
);

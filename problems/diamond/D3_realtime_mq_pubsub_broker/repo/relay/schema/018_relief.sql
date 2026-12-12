CREATE TABLE IF NOT EXISTS duty_pilot (
    lane TEXT NOT NULL,
    subscriber TEXT NOT NULL,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(lane,subscriber,kind,name)
);

CREATE TABLE IF NOT EXISTS handover_event (
  sequence INTEGER PRIMARY KEY,
  plan INTEGER NOT NULL REFERENCES handover_stage(sequence),
  occurred_at INTEGER NOT NULL,
  station TEXT NOT NULL CHECK (station IN ('web', 'counter', 'sweeper')),
  event TEXT NOT NULL CHECK (event IN ('staged', 'applied', 'expired', 'blocked')),
  detail TEXT,
  UNIQUE(plan, event)
);

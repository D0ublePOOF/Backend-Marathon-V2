CREATE TABLE IF NOT EXISTS handover_stage (
  sequence INTEGER PRIMARY KEY,
  sku TEXT NOT NULL REFERENCES inventory(sku),
  sheet TEXT NOT NULL,
  proposed_revision INTEGER NOT NULL,
  instructions TEXT NOT NULL,
  station TEXT NOT NULL CHECK (station IN ('web', 'counter')),
  created_at INTEGER NOT NULL,
  deadline INTEGER,
  state TEXT NOT NULL CHECK (state IN ('ready', 'applied', 'expired', 'blocked')),
  result TEXT,
  classified_at INTEGER,
  UNIQUE(sku, sheet)
);

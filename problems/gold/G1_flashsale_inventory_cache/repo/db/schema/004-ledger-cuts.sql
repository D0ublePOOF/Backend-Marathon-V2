CREATE TABLE IF NOT EXISTS ledger_cut (
  sku TEXT NOT NULL REFERENCES inventory(sku),
  cut TEXT NOT NULL,
  kind TEXT,
  through INTEGER NOT NULL,
  PRIMARY KEY(sku, cut)
);

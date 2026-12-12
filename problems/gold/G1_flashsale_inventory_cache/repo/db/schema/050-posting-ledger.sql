CREATE TABLE IF NOT EXISTS posting_ledger (
  sequence INTEGER PRIMARY KEY,
  sku TEXT NOT NULL REFERENCES inventory(sku),
  kind TEXT NOT NULL,
  subject TEXT NOT NULL,
  detail TEXT NOT NULL CHECK (json_valid(detail))
);

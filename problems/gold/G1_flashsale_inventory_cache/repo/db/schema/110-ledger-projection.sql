CREATE VIEW IF NOT EXISTS posting_ledger_balance AS
  SELECT entry.sequence, entry.sku,
    json_extract(entry.detail, '$.prior_revision') AS prior_revision,
    json_extract(entry.detail, '$.revision') AS revision,
    json_extract(entry.detail, '$.available') AS available,
    json_extract(entry.detail, '$.reserved') AS reserved,
    json_extract(entry.detail, '$.sold') AS sold,
    json_extract(entry.detail, '$.change_available') AS change_available,
    json_extract(entry.detail, '$.change_reserved') AS change_reserved,
    json_extract(entry.detail, '$.change_sold') AS change_sold
  FROM posting_ledger entry WHERE entry.kind = 'balance';

SELECT entry.sequence, entry.revision, entry.available, entry.reserved, entry.sold
FROM posting_ledger_balance entry JOIN inventory stock ON stock.sku = entry.sku
WHERE stock.sku = ? AND (entry.available < 0 OR entry.reserved < 0 OR entry.sold < 0
  OR entry.available + entry.reserved + entry.sold <> stock.total_stock)
ORDER BY entry.sequence;

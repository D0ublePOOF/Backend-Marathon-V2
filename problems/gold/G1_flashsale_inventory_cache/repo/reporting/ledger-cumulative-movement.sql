SELECT revision,
  sum(change_available) OVER till_posting AS net_available,
  sum(change_reserved) OVER till_posting AS net_reserved,
  sum(change_sold) OVER till_posting AS net_sold
FROM posting_ledger_balance WHERE sku = ?
WINDOW till_posting AS (ORDER BY sequence ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
ORDER BY sequence;

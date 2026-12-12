SELECT sequence, prior_revision, revision
FROM (
  SELECT sequence, prior_revision, revision, lag(revision) OVER (ORDER BY sequence) AS last_revision
  FROM posting_ledger_balance WHERE sku = ?
) WHERE prior_revision + 1 <> revision OR (last_revision IS NOT NULL AND last_revision <> prior_revision)
ORDER BY sequence;

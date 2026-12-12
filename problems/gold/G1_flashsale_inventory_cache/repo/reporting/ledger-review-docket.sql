SELECT stage.sheet, stage.proposed_revision, stage.classified_at, stage.state,
  count(posting.sequence) AS later_balance_moves
FROM handover_stage stage LEFT JOIN posting_ledger_balance posting
  ON posting.sku=stage.sku AND posting.revision>stage.proposed_revision
WHERE stage.sku = ? AND stage.state IN ('ready', 'blocked')
GROUP BY stage.sequence ORDER BY stage.sequence;

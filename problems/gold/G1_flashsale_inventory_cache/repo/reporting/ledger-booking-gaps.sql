SELECT stage.sheet, stage.state, booked.sequence AS posting_sequence
FROM handover_stage stage LEFT JOIN posting_ledger booked
  ON booked.kind = 'handover' AND booked.sku = stage.sku AND booked.subject = stage.sheet
WHERE stage.sku = ? AND ((stage.state = 'applied' AND booked.sequence IS NULL)
  OR (stage.state <> 'applied' AND booked.sequence IS NOT NULL))
ORDER BY stage.sequence;

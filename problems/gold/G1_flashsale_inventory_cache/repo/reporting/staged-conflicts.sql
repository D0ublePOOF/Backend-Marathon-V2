SELECT sheet, proposed_revision AS expected_revision, classified_at,
  json_extract(result, '$.detail') AS reason FROM handover_progress
WHERE sku = ? AND state = 'blocked' ORDER BY classified_at, sequence;

SELECT sheet, json_extract(result, '$.balance.revision') AS posted_revision,
  json_extract(result, '$.balance.available') AS available,
  json_extract(result, '$.balance.reserved') AS reserved,
  json_extract(result, '$.balance.sold') AS sold
FROM handover_progress WHERE sku = ? AND state = 'applied' ORDER BY sequence;

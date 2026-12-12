UPDATE repair_item SET state = 'leased', worker = :worker, receipt = :receipt, expires = :expires, attempt = attempt + 1
WHERE ticket = :ticket AND doc = :doc AND attempt = :attempt
  AND (state = 'queued' OR (state = 'leased' AND expires <= :now));

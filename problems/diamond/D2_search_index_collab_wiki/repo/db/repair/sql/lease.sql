UPDATE repair_item SET state = 'leased', worker = :worker, receipt = :receipt, expires = :expires, attempt = attempt + 1
WHERE ticket = :ticket AND doc = :doc AND state IN ('queued', 'leased');

UPDATE repair_item SET state = :state
WHERE ticket = :ticket AND doc = :doc AND state = 'leased' AND worker = :worker
  AND receipt = :receipt AND attempt = :attempt AND expires > :now;

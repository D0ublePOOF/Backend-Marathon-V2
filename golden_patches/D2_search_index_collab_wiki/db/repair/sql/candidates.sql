SELECT position, doc, revision, state, attempt, worker, receipt, expires FROM repair_item
WHERE ticket = :ticket AND (state = 'queued' OR (state = 'leased' AND expires <= :now))
ORDER BY position LIMIT :count;

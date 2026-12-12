SELECT position, doc, revision, state, attempt, expires FROM repair_item
        WHERE ticket = :ticket AND position >= :offset ORDER BY position LIMIT :count;

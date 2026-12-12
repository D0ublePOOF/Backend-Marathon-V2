SELECT position, doc, revision, state, attempt, worker, receipt, expires FROM repair_item
        WHERE ticket = :ticket AND doc = :doc;

SELECT state, count(*) AS total FROM repair_item WHERE ticket = :ticket GROUP BY state;

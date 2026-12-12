SELECT user_id, SUM(qty) AS units, COUNT(*) AS shipments FROM reservations
WHERE sku=? AND status='confirmed' GROUP BY user_id ORDER BY user_id;

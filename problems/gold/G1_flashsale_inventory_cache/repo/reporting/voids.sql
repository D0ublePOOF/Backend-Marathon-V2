SELECT status, user_id, COUNT(*) AS events FROM reservations
WHERE sku=? AND status IN ('cancelled','expired') GROUP BY status, user_id ORDER BY status, user_id;

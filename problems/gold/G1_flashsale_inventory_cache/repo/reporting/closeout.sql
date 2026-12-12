SELECT status, COUNT(*) AS receipts, SUM(qty) AS units
FROM reservations WHERE sku=? GROUP BY status ORDER BY status;

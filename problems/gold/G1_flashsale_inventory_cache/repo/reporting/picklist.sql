SELECT reservation_id, user_id, qty, expires_at FROM reservations
WHERE sku=? AND status='reserved' ORDER BY expires_at,reservation_id;

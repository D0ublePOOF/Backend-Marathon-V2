SELECT user_id,receipt,status,qty FROM reservations
WHERE sku=? ORDER BY created_at,reservation_id;

SELECT CAST(expires_at / 3600 AS INTEGER) AS cutoff_hour, SUM(qty) AS open_units
FROM reservations WHERE sku=? AND status='reserved' GROUP BY cutoff_hour ORDER BY cutoff_hour;

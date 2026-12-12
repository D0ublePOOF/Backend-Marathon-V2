SELECT MIN(created_at) AS first_order, MAX(created_at) AS last_order, SUM(qty) AS entered_units
FROM reservations WHERE sku=?;

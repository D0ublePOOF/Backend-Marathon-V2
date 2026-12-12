SELECT p.ref, p.fee AS expected, COALESCE(l.delta,0) AS booked FROM vouchers p
LEFT JOIN legs l ON l.ref=p.ref AND l.account='@fees' WHERE p.kind='P' ORDER BY p.ref

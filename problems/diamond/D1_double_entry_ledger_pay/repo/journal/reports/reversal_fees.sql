SELECT r.ref, p.ref AS source, p.fee, COALESCE(l.delta,0) AS returned
FROM vouchers r JOIN vouchers p ON r.origin=p.ref LEFT JOIN legs l ON l.ref=r.ref AND l.account='@fees'
ORDER BY source

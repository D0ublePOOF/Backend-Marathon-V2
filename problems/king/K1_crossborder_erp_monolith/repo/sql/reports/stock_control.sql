SELECT warehouse,SUM(units) AS balance
FROM moves
WHERE tenant=?
GROUP BY warehouse
ORDER BY warehouse;

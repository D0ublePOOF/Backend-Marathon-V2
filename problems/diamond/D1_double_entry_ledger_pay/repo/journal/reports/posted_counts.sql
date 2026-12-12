SELECT kind, COUNT(*) AS total, MIN(amount) AS smallest, MAX(amount) AS largest
FROM vouchers GROUP BY kind ORDER BY kind

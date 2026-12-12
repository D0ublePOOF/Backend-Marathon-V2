SELECT lane,COUNT(*) AS orders,SUM(units) AS units
FROM sales
WHERE tenant=?
GROUP BY lane
ORDER BY lane;

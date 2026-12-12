SELECT doc,COUNT(*) AS warehouses
FROM dispatches
WHERE tenant=?
GROUP BY doc HAVING COUNT(*)>1
ORDER BY doc;

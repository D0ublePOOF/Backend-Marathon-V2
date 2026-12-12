SELECT doc,COUNT(*) AS receipts,SUM(units) AS units
FROM returns
WHERE tenant=?
GROUP BY doc
ORDER BY doc;

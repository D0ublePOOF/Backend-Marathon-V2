SELECT doc,units,lane
FROM sales
WHERE tenant=?
ORDER BY doc;

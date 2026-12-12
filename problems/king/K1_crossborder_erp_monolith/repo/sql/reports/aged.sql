SELECT doc,units,returned
FROM sales
WHERE tenant=? AND returned<units
ORDER BY doc;

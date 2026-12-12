SELECT doc,units-returned AS outstanding
FROM sales
WHERE tenant=? AND units>returned
ORDER BY doc;

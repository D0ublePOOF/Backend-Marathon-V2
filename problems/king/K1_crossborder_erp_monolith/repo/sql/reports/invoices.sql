SELECT doc,rate,unit_minor,total
FROM sales
WHERE tenant=?
ORDER BY doc;

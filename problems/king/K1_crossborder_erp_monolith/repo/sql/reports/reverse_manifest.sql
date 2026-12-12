SELECT doc,warehouse,credited
FROM dispatches
WHERE tenant=? AND credited>0
ORDER BY doc,seq;

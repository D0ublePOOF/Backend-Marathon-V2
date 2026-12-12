SELECT doc,seq,warehouse,units
FROM dispatches
WHERE tenant=?
ORDER BY doc,seq;

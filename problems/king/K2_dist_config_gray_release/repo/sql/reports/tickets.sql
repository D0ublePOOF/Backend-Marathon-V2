SELECT request,action,generation
FROM changes
WHERE tenant=?
ORDER BY generation;

SELECT kind,COUNT(*) AS documents
FROM receipts
WHERE tenant=?
GROUP BY kind
ORDER BY kind;

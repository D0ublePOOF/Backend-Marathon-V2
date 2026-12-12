SELECT i.id AS invoice,p.kind,p.cents,i.amount,i.voided
FROM invoice i LEFT JOIN posting p ON p.tenant=i.tenant AND p.invoice=i.id
WHERE i.tenant=?1 AND i.period=?2
ORDER BY i.id COLLATE BINARY,p.id;

SELECT p.invoice,p.kind,p.cents,i.amount,i.voided
FROM posting p JOIN invoice i ON i.tenant=p.tenant AND i.id=p.invoice
WHERE p.tenant=?1 AND i.period=?2 AND i.voided=0
ORDER BY p.id;

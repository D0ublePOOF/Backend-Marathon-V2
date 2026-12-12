SELECT i.tenant,i.id,sum(p.cents) AS net FROM invoice i JOIN posting p ON p.tenant=i.tenant AND p.invoice=i.id WHERE i.voided=1 GROUP BY i.tenant,i.id HAVING sum(p.cents)<>0;

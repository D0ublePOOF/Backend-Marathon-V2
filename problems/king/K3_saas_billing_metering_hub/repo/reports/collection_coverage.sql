SELECT i.tenant, i.period, i.id AS invoice, i.voided, p.plan, CAST(i.amount AS TEXT) AS principal
FROM invoice AS i JOIN collection_plan AS p ON p.tenant=i.tenant AND p.invoice=i.id
WHERE i.voided=0
ORDER BY i.tenant, i.period, i.id;

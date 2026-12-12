SELECT i.tenant, i.period, i.id AS invoice, i.voided, p.plan, CAST(i.amount AS TEXT) AS principal
FROM invoice AS i LEFT JOIN collection_plan AS p ON p.tenant=i.tenant AND p.invoice=i.id
ORDER BY i.tenant, i.period, i.id;

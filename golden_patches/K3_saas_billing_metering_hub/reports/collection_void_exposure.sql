SELECT i.tenant, i.id AS invoice, p.plan, CAST(SUM(CAST(c.minor AS INTEGER)) AS TEXT) AS unresolved,
       COUNT(*) AS payments
FROM invoice AS i JOIN collection_plan AS p ON p.tenant=i.tenant AND p.invoice=i.id
JOIN collection_payment AS c ON c.tenant=p.tenant AND c.plan=p.plan
WHERE i.voided=1 AND c.reversed=0
GROUP BY i.tenant, i.id, p.plan
ORDER BY i.tenant, p.plan;

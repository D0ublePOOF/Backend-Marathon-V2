SELECT p.tenant, p.plan, p.invoice, j.value ->> '$.period' AS period,
       j.value ->> '$.date' AS date, j.value ->> '$.due' AS due,
       j.value ->> '$.minor' AS minor
FROM collection_plan AS p, json_each(p.receipt, '$.installments') AS j
ORDER BY p.tenant, due, p.plan, j.key;

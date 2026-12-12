SELECT p.tenant, p.plan, p.invoice, j.value ->> '$.period' AS period,
       j.value ->> '$.date' AS date, j.value ->> '$.due' AS due,
       CAST(CAST(p.receipt ->> '$.principal' AS INTEGER) / json_array_length(p.receipt, '$.installments') AS TEXT) AS minor
FROM collection_plan AS p, json_each(p.receipt, '$.installments') AS j
ORDER BY p.tenant, due, p.plan, j.key;

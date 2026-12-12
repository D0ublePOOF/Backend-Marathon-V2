SELECT json_extract(detail, '$.state') AS outcome, count(*) AS tickets,
       sum(json_extract(detail, '$.qty')) AS units
FROM posting_ledger WHERE sku = ? AND kind = 'settlement'
GROUP BY outcome ORDER BY outcome;

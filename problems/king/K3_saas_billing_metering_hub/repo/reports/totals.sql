SELECT tenant,sum(cents) AS receivable FROM posting GROUP BY tenant ORDER BY tenant;

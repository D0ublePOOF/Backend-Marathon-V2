SELECT tenant,period,count(*) AS invoices FROM invoice GROUP BY tenant,period HAVING count(*)>1;

SELECT c.tenant,c.period,c.plan FROM cycle c WHERE NOT EXISTS (SELECT 1 FROM invoice i WHERE i.tenant=c.tenant AND i.period=c.period AND i.voided=0);

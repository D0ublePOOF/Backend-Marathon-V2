SELECT id,amount FROM invoice WHERE tenant=?1 AND period=?2 AND voided=0;

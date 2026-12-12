SELECT tenant,period,id,amount FROM invoice WHERE voided=0 ORDER BY tenant,period;

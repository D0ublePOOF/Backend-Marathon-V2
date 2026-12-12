CREATE UNIQUE INDEX IF NOT EXISTS live_invoice ON invoice(tenant,period) WHERE voided=0;

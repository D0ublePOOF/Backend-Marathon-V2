SELECT meter,value,1 AS billable FROM meter_reading WHERE tenant=?1 AND period=?2 ORDER BY meter,instant;

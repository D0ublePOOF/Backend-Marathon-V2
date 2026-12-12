WITH local AS (
    SELECT meter,value,period,instant FROM meter_reading WHERE tenant=?1 AND period=?2
), last_prior AS (
    SELECT p.meter,p.value,p.period,p.instant,
           ROW_NUMBER() OVER (PARTITION BY p.meter ORDER BY p.instant DESC) AS place
    FROM meter_reading p
    WHERE p.tenant=?1 AND p.period<?2 AND p.meter IN (SELECT meter FROM local)
), journal AS (
    SELECT meter,value,instant,1 AS billable FROM local
    UNION ALL
    SELECT meter,value,instant,0 AS billable FROM last_prior WHERE place=1
)
SELECT meter,value,billable FROM journal ORDER BY meter,instant;

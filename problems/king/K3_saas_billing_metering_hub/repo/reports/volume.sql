SELECT tenant,period,SUM(units) AS units
FROM (
    SELECT tenant,period,quantity AS units FROM usage
    UNION ALL
    SELECT tenant,period,units FROM meter_rollup
)
GROUP BY tenant,period
ORDER BY tenant,period;

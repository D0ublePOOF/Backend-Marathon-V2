SELECT owner,COUNT(*) AS held,MIN(until_ms) AS first_expiry FROM traffic
WHERE lane=:lane AND state='leased' GROUP BY owner ORDER BY owner

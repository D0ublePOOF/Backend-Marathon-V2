SELECT subscriber,MAX(seq) AS last_completed FROM traffic WHERE lane=:lane AND state='done'
GROUP BY subscriber ORDER BY subscriber
